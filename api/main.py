from typing import Annotated, Literal
from fastapi import FastAPI, Query, Request, Response, Depends
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import func, select
from starlette.concurrency import run_in_threadpool

import ai
import auth
import counter
import media
import problem
import realtime
import tutor
import profile_api
import schemas as s
import services as svc
from auth import AdminUser, CurrentUser, SessionDep
from config import settings
from graphql_api import graphql_app
from models import Course, Enrollment, Student, User
from realtime import broadcast

class CatalogCORS(CORSMiddleware):
    def preflight_response(self, request_headers):
        result = super().preflight_response(request_headers)
        if result.status_code < 400:
            return result
        return problem.JSONResponse({"type": "https://example.com/problems/cors-denied",
                                     "title": "Origin or method denied", "status": 400},
                                    status_code=400, media_type="application/problem+json")


app = FastAPI(title="NEXUS Academy", version="1.0", redirect_slashes=False,
              openapi_url=None if settings.production else "/openapi.json",
              docs_url=None if settings.production else "/docs", redoc_url=None if settings.production else "/redoc")
problem.install(app)
counter.install(app)
app.add_middleware(CatalogCORS, allow_origins=[settings.frontend_origin],
                   allow_methods=["GET"], allow_headers=["Accept"], allow_credentials=False,
                   expose_headers=["X-Total-Count", "X-SQL-Queries"])
app.include_router(auth.router)
app.include_router(tutor.router)
app.include_router(profile_api.router)
app.include_router(realtime.router)
app.include_router(graphql_app, prefix="/graphql")
OptionalUser = Annotated[User | None, Depends(auth.get_optional_user)]
Page = Annotated[int, Query(ge=1, le=2147483647)]
Size = Annotated[int, Query(ge=1, le=100)]
Top = Annotated[int, Query(ge=1, le=10)]


@app.get("/health", response_model=s.Health)
def health(db: SessionDep):
    db.scalar(select(1))
    return {"status": "ok"}


@app.get("/me", response_model=s.UserOut)
def me(user: CurrentUser):
    return user


@app.get("/courses", response_model=list[s.CourseOut])
def courses(db: SessionDep, response: Response, is_elective: bool | None = None,
            level: s.Level | None = None, sort: Literal["popular", "title"] = "popular",
            page: Page = 1, page_size: Size = 20):
    rows, total = svc.catalog(db, elective=is_elective, level=level, sort=sort, page=page, size=page_size)
    response.headers["X-Total-Count"] = str(total)
    return rows


@app.get("/courses/{id}", response_model=s.CourseOut)
def course(id: str, db: SessionDep):
    return svc.course(db, id)


@app.post("/courses", status_code=201, response_model=s.CourseOut)
def create_course(data: s.CourseIn, db: SessionDep, user: AdminUser):
    obj = svc.save_course(db, data)
    ai.index_one(db, obj.id)
    return svc.course(db, obj.id)


@app.put("/courses/{id}", response_model=s.CourseOut)
async def update_course(id: str, data: s.CourseEdit, db: SessionDep, user: AdminUser):
    svc.save_course(db, data, id)
    await broadcast("course.updated", id)
    await run_in_threadpool(ai.index_one, db, id)
    return svc.course(db, id)


@app.delete("/courses/{id}", status_code=204)
async def delete_course(id: str, db: SessionDep, user: AdminUser):
    for key in svc.delete_course(db, id):
        media.remove(key)
    await broadcast("course.deleted", id)


@app.post("/courses/{id}/like", response_model=s.CourseOut)
async def like_course(id: str, db: SessionDep, user: CurrentUser):
    obj = svc.like_course(db, id)
    await broadcast("course.liked", id, likes=obj.likes)
    return svc.course(db, id)


@app.get("/stats/courses", response_model=list[s.CourseStats])
def stats(db: SessionDep):
    n = func.count(Enrollment.id).label("enrolled")
    return db.execute(select(Course.id.label("course_id"), n).outerjoin(Course.enrollments)
                      .group_by(Course.id).order_by(n.desc(), Course.id)).all()


@app.post("/students", status_code=201, response_model=s.StudentOut)
def create_student(data: s.StudentIn, db: SessionDep, user: AdminUser):
    return svc.create_student(db, data)


@app.get("/students/{id}", response_model=s.StudentOut)
def student(id: int, db: SessionDep, user: CurrentUser):
    svc.owner(user, id)
    return svc.required(db, Student, id)


def details():
    return (select(Enrollment.id, Enrollment.course_id, Enrollment.student_id, Enrollment.enrolled_at,
                   Course.title.label("course_title"), Student.name.label("student_name"))
            .join(Enrollment.course).join(Enrollment.student).order_by(Enrollment.id))


@app.get("/students/{id}/enrollments", response_model=list[s.EnrollmentDetail])
def student_enrollments(id: int, db: SessionDep, user: CurrentUser, page: Page = 1, page_size: Size = 20):
    svc.owner(user, id)
    svc.required(db, Student, id)
    return db.execute(details().where(Enrollment.student_id == id).limit(page_size).offset((page-1)*page_size)).all()


@app.get("/enrollments", response_model=list[s.EnrollmentDetail])
def enrollments(db: SessionDep, user: AdminUser, page: Page = 1, page_size: Size = 20):
    return db.execute(details().limit(page_size).offset((page-1)*page_size)).all()


@app.post("/enrollments", status_code=201, response_model=s.EnrollmentOut)
async def enroll(data: s.EnrollmentIn, db: SessionDep, user: CurrentUser):
    result = svc.enroll(db, data.course_id, data.student_id, user)
    await broadcast("enrollment.created", data.course_id, enrolled=svc.enrollment_count(db, data.course_id))
    return result


@app.delete("/enrollments/{id}", status_code=204)
async def cancel(id: int, db: SessionDep, user: CurrentUser):
    cid = svc.cancel(db, user, id)
    await broadcast("enrollment.deleted", cid, enrolled=svc.enrollment_count(db, cid))


def summary(row, admin=False, detail=False):
    fields = s.LessonPublic.model_validate(row).model_dump()
    if admin or detail:
        fields.update(has_video=bool(row.video_key), video_type=row.video_type, video_size=row.video_size)
    if detail:
        fields.update(description=row.description, course_id=row.course_id, resources=row.resources)
    return fields


@app.get("/courses/{id}/lessons", response_model=list[s.LessonAdmin | s.LessonPublic])
def list_lessons(id: str, db: SessionDep, user: OptionalUser):
    svc.required(db, Course, id)
    admin = user is not None and user.role == "admin"
    return [summary(row, admin) for row in svc.lessons_for(db, [id], admin)[id]]


@app.post("/courses/{id}/lessons", status_code=201, response_model=s.LessonDetail)
async def create_lesson(id: str, data: s.LessonIn, db: SessionDep, user: AdminUser):
    row = svc.save_lesson(db, data, cid=id)
    await broadcast("course.updated", id)
    return summary(row, detail=True)


@app.get("/lessons/{id}", response_model=s.LessonDetail)
def lesson(id: int, db: SessionDep, user: CurrentUser):
    return summary(svc.access_lesson(db, user, id), detail=True)


@app.put("/lessons/{id}", response_model=s.LessonDetail)
async def update_lesson(id: int, data: s.LessonIn, db: SessionDep, user: AdminUser):
    row = svc.save_lesson(db, data, lid=id)
    await broadcast("course.updated", row.course_id)
    return summary(row, detail=True)


@app.delete("/lessons/{id}", status_code=204)
async def delete_lesson(id: int, db: SessionDep, user: AdminUser):
    row = svc.delete_lesson(db, id)
    media.remove(row.video_key)
    await broadcast("course.updated", row.course_id)


BINARY = {t: {"schema": {"type": "string", "format": "binary"}} for t in ("video/mp4", "video/webm")}


@app.put("/lessons/{id}/video", response_model=s.LessonDetail,
         openapi_extra={"requestBody": {"required": True, "content": BINARY}})
async def upload_video(id: int, request: Request, db: SessionDep, user: AdminUser):
    row = await media.upload(request, db, id)
    await broadcast("course.updated", row.course_id)
    return summary(row, detail=True)


@app.get("/lessons/{id}/video", response_class=Response, responses={
    200: {"description": "Whole video", "content": BINARY},
    206: {"description": "Single byte range", "content": BINARY}})
def video(id: int, request: Request, db: SessionDep, user: CurrentUser):
    row = svc.access_lesson(db, user, id)
    result = media.stream(request, row)
    db.close()
    return result


@app.put("/lessons/{id}/progress", response_model=s.Progress)
def mark_completed(id: int, data: s.Completion, db: SessionDep, user: CurrentUser):
    return svc.mark(db, user, id, data.completed)


@app.get("/courses/{id}/progress", response_model=s.Progress)
def my_progress(id: str, db: SessionDep, user: CurrentUser):
    return svc.progress(db, user, id)


@app.get("/favorites", response_model=list[s.CourseOut])
def favorites(db: SessionDep, user: CurrentUser, response: Response, page: Page = 1, page_size: Size = 20):
    rows, total = svc.catalog(db, favorites=svc.student_id(user), page=page, size=page_size)
    response.headers["X-Total-Count"] = str(total)
    return rows


@app.put("/favorites/{id}", status_code=204)
def save_favorite(id: str, db: SessionDep, user: CurrentUser):
    svc.favorite(db, user, id, True)


@app.delete("/favorites/{id}", status_code=204)
def remove_favorite(id: str, db: SessionDep, user: CurrentUser):
    svc.favorite(db, user, id, False)


@app.get("/lessons/{id}/position", response_model=s.Position)
def get_position(id: int, db: SessionDep, user: CurrentUser):
    return {"positionSeconds": svc.playback(db, user, id)}


@app.put("/lessons/{id}/position", response_model=s.Position)
def save_position(id: int, data: s.Position, db: SessionDep, user: CurrentUser):
    return {"positionSeconds": svc.playback(db, user, id, data.position_seconds)}


@app.get("/courses/{id}/similar", response_model=list[s.Hit])
def similar(id: str, db: SessionDep, limit: Top = 4):
    return ai.similar(db, id, limit)


@app.get("/search", response_model=list[s.Hit])
def search(q: Annotated[str, Query(min_length=2, max_length=200, pattern=r"\S")],
           db: SessionDep, user: CurrentUser, limit: Top = 5):
    svc.ai_budget.take(user.id)
    return [hit for _, hit in ai.rank(db, ai.embed(q), limit)]


@app.post("/ai/recommend", response_model=s.Recommendations)
def recommend(data: s.Interest, db: SessionDep, user: CurrentUser):
    svc.ai_budget.take(user.id)
    return ai.recommend(db, user, data.interests)


@app.post("/ai/ask", response_model=s.Answer)
def ask(data: s.Question, db: SessionDep, user: CurrentUser):
    svc.ai_budget.take(user.id)
    return ai.ask(db, data.question)


default_openapi = app.openapi


def documented():
    schema = default_openapi()
    schema["components"]["schemas"]["Problem"] = {
        "type": "object", "required": ["status", "type", "title"],
        "properties": {"type": {"type": "string"}, "status": {"type": "integer"},
                       "title": {"type": "string"}, "detail": {"type": "string"},
                       "instance": {"type": "string"}, "errors": {"type": "array", "items": {"type": "object",
                       "properties": {"field": {"type": "string"}, "message": {"type": "string"}}}}}}
    for path, methods in schema["paths"].items():
        for method, operation in methods.items():
            codes = {500, 503}
            if operation.get("security") or path == "/auth/login":
                codes.add(401)
            if operation.get("security"):
                codes.add(403)
            if "{" in path or path == "/enrollments" and method == "post":
                codes.add(404)
            if method == "post" and path in ("/auth/register", "/enrollments", "/students", "/courses") or (
                method == "delete" and path == "/courses/{id}"):
                codes.add(409)
            if path in ("/auth/login", "/ai/ask", "/ai/recommend", "/search"):
                codes.add(429)
            if path.startswith("/chats") and method == "post":
                codes.update([409, 429])
            if path.startswith("/ai/"):
                codes.add(502)
            if path == '/account/avatar' and method == 'put':
                codes.update([413, 415, 429])
            if path == '/account/avatar' and method == 'get':
                codes.add(404)
            if path == '/account/password':
                codes.add(429)
            if path.endswith("/video"):
                codes.update([413, 415] if method == "put" else [416])
            if "422" in operation["responses"] or method in ("put", "post"):
                codes.add(422)
            for code in codes:
                operation["responses"][str(code)] = {
                    "description": problem.HTTPStatus(code).phrase,
                    "content": {"application/problem+json": {"schema": {"$ref": "#/components/schemas/Problem"}}}}
    return schema


app.openapi = documented
