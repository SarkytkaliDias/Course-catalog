from collections import defaultdict
from datetime import datetime
from typing import Annotated

import strawberry
from fastapi import Depends
from graphql import GraphQLError
from sqlalchemy import select, func
from sqlalchemy.orm import Session
from strawberry.dataloader import DataLoader
from strawberry.extensions import (
    DisableIntrospection,
    MaskErrors,
    MaxAliasesLimiter,
    QueryDepthLimiter,
)
from strawberry.fastapi import BaseContext, GraphQLRouter
from strawberry.permission import BasePermission
from strawberry.types import Info

from auth import get_optional_user
from services import can_access_student
from realtime import broadcast
from config import settings
from db import get_db
from models import Course, Enrollment, Student, User
import services


def check_limit(limit: int) -> int:
    if not 1 <= limit <= 100:
        raise GraphQLError("limit must be between 1 and 100")
    return limit


def parse_id(value: strawberry.ID) -> int:
    try:
        return int(value)
    except ValueError:
        raise GraphQLError(f"Invalid ID: {value!r}") from None


def should_mask(error: GraphQLError) -> bool:
    """Hide unexpected exceptions; our GraphQLError and query errors stay visible."""
    original = error.original_error
    return original is not None and not isinstance(original, GraphQLError)


def batch_loader(db: Session, column, many: bool = False) -> DataLoader:
    """Collect keys and load all rows with one IN (...) query, preserving key order."""
    model = column.class_

    async def load(keys: list) -> list:
        rows = db.scalars(select(model).where(column.in_(keys))).all()
        groups = defaultdict(list)
        for row in rows:
            groups[getattr(row, column.key)].append(row)
        if many:
            return [groups[key] for key in keys]
        return [groups[key][0] if groups[key] else None for key in keys]

    return DataLoader(load_fn=load)


class Context(BaseContext):
    """Per request: session, current user and DataLoader caches live for one request."""

    def __init__(self, db: Session, user: User | None):
        super().__init__()
        self.db = db
        self.user = user
        async def load_lessons(keys):
            groups = services.lessons_for(db, keys)
            return [groups[k] for k in keys]

        async def load_counts(keys):
            rows = db.execute(select(Enrollment.course_id, func.count()).where(
                Enrollment.course_id.in_(keys)).group_by(Enrollment.course_id))
            counts = {k: v for k, v in rows}
            return [counts.get(k, 0) for k in keys]

        async def load_progress(keys):
            return services.progress_batch(db, keys, user.student_id if user else None)

        self.lessons = DataLoader(load_fn=load_lessons)
        self.counts = DataLoader(load_fn=load_counts)
        self.progress = DataLoader(load_fn=load_progress)
        self.course = batch_loader(db, Course.id)
        self.student = batch_loader(db, Student.id)
        self.enrollments_of_course = batch_loader(db, Enrollment.course_id, many=True)
        self.enrollments_of_student = batch_loader(db, Enrollment.student_id, many=True)


def get_context(
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User | None, Depends(get_optional_user)],
) -> Context:
    return Context(db, user)


class IsAuthenticated(BasePermission):
    message = "Authentication required"

    def has_permission(self, source, info: Info, **kwargs) -> bool:
        return info.context.user is not None


class IsAdmin(BasePermission):
    message = "Admin role required"

    def has_permission(self, source, info: Info, **kwargs) -> bool:
        user = info.context.user
        return user is not None and user.role == "admin"


class IsSelfOrAdmin(BasePermission):
    """For Student fields: source is the student row itself."""

    message = "Not allowed to read this field"

    def has_permission(self, source, info: Info, **kwargs) -> bool:
        user = info.context.user
        return user is not None and can_access_student(user, int(source.id))


@strawberry.type(name="User")
class UserType:
    id: strawberry.ID
    email: str
    role: str


@strawberry.type
class Lesson:
    id: strawberry.ID
    position: int
    title: str
    duration_seconds: int
    is_preview: bool


@strawberry.type
class Progress:
    completed_lesson_ids: list[strawberry.ID]
    completed_lessons: int
    total_lessons: int
    percent: int
    next_lesson_id: strawberry.ID | None
    resume_lesson_id: strawberry.ID | None
    position_seconds: int


@strawberry.type(name="Course")
class CourseType:
    id: strawberry.ID
    title: str
    description: str
    credits: int
    is_elective: bool
    likes: int
    level: str

    @strawberry.field
    async def enrolled_count(self, info: Info) -> int:
        return await info.context.counts.load(self.id)

    @strawberry.field
    async def lessons(self, info: Info) -> list[Lesson]:
        return await info.context.lessons.load(self.id)

    @strawberry.field
    async def lessons_count(self, info: Info) -> int:
        return len(await info.context.lessons.load(self.id))

    @strawberry.field
    async def duration_seconds(self, info: Info) -> int:
        return sum(row.duration_seconds for row in await info.context.lessons.load(self.id))

    @strawberry.field(permission_classes=[IsAdmin])
    async def enrollments(self, info: Info) -> list["EnrollmentType"]:
        return await info.context.enrollments_of_course.load(self.id)


@strawberry.type(name="Student")
class StudentType:
    id: strawberry.ID
    name: str
    email: str | None = strawberry.field(permission_classes=[IsSelfOrAdmin])

    @strawberry.field(permission_classes=[IsSelfOrAdmin])
    async def enrollments(self, info: Info) -> list["EnrollmentType"]:
        return await info.context.enrollments_of_student.load(int(self.id))


@strawberry.type(name="Enrollment")
class EnrollmentType:
    id: strawberry.ID
    enrolled_at: datetime
    course_id: strawberry.Private[str]
    student_id: strawberry.Private[int]

    @strawberry.field
    async def progress(self, info: Info) -> Progress:
        if not can_access_student(info.context.user, self.student_id):
            raise GraphQLError("Forbidden")
        return await info.context.progress.load((self.student_id, self.course_id))

    @strawberry.field
    async def course(self, info: Info) -> CourseType:
        return await info.context.course.load(self.course_id)

    @strawberry.field
    async def student(self, info: Info) -> StudentType:
        return await info.context.student.load(self.student_id)


@strawberry.type
class Query:
    @strawberry.field
    def courses(
        self,
        info: Info,
        is_elective: bool | None = None,
        limit: int = 20,
    ) -> list[CourseType]:
        stmt = select(Course).order_by(Course.likes.desc(), Course.id)
        if is_elective is not None:
            stmt = stmt.where(Course.is_elective == is_elective)
        stmt = stmt.limit(check_limit(limit))
        return info.context.db.scalars(stmt).all()

    @strawberry.field
    def course(self, info: Info, id: strawberry.ID) -> CourseType | None:
        return info.context.db.get(Course, str(id))

    @strawberry.field(permission_classes=[IsAuthenticated])
    def me(self, info: Info) -> UserType:
        return info.context.user

    @strawberry.field(permission_classes=[IsAdmin])
    def students(self, info: Info, limit: int = 20) -> list[StudentType]:
        stmt = select(Student).order_by(Student.id).limit(check_limit(limit))
        return info.context.db.scalars(stmt).all()

    @strawberry.field(permission_classes=[IsAuthenticated])
    def student(self, info: Info, id: strawberry.ID) -> StudentType | None:
        if not can_access_student(info.context.user, parse_id(id)):
            raise GraphQLError("Forbidden")
        return info.context.db.get(Student, parse_id(id))

    @strawberry.field(permission_classes=[IsAdmin])
    def enrollments(self, info: Info, limit: int = 20) -> list[EnrollmentType]:
        stmt = select(Enrollment).order_by(Enrollment.id).limit(check_limit(limit))
        return info.context.db.scalars(stmt).all()


@strawberry.type
class UserError:
    code: str
    message: str


@strawberry.input
class EnrollInput:
    course_id: strawberry.ID
    student_id: strawberry.ID


@strawberry.type
class EnrollPayload:
    enrollment: EnrollmentType | None = None
    user_errors: list[UserError] = strawberry.field(default_factory=list)


@strawberry.type
class LikePayload:
    course: CourseType | None = None
    user_errors: list[UserError] = strawberry.field(default_factory=list)


def as_user_errors(err: services.ServiceError) -> list[UserError]:
    return [UserError(code=err.code, message=err.message)]


@strawberry.type
class Mutation:
    @strawberry.mutation(permission_classes=[IsAuthenticated])
    async def enroll(self, info: Info, input: EnrollInput) -> EnrollPayload:
        try:
            enrollment = services.enroll(
                info.context.db,
                str(input.course_id),
                parse_id(input.student_id), info.context.user,
            )
        except services.ServiceError as err:
            if err.code == "forbidden":
                raise GraphQLError("Forbidden") from None
            return EnrollPayload(user_errors=as_user_errors(err))
        cid = enrollment.course_id
        info.context.enrollments_of_student.clear_all()
        info.context.enrollments_of_course.clear_all()
        info.context.counts.clear_all()
        await broadcast("enrollment.created", cid, enrolled=services.enrollment_count(info.context.db, cid))
        return EnrollPayload(enrollment=enrollment)

    @strawberry.mutation(permission_classes=[IsAuthenticated])
    async def like_course(self, info: Info, id: strawberry.ID) -> LikePayload:
        try:
            course = services.like_course(info.context.db, str(id))
        except services.ServiceError as err:
            return LikePayload(user_errors=as_user_errors(err))
        await broadcast("course.liked", course.id, likes=course.likes)
        return LikePayload(course=course)


extensions = [
    QueryDepthLimiter(max_depth=5),
    MaxAliasesLimiter(max_alias_count=10),
    MaskErrors(should_mask_error=should_mask),
]
if settings.production or not settings.graphql_introspection:
    extensions.append(DisableIntrospection())

schema = strawberry.Schema(query=Query, mutation=Mutation, extensions=extensions)
graphql_app = GraphQLRouter(schema, context_getter=get_context, graphql_ide=None, include_in_schema=False)
# Only POST is part of the catalog protocol. No second subscription socket or mutations via GET.
graphql_app.routes[:] = [r for r in graphql_app.routes if "POST" in getattr(r, "methods", set())]
