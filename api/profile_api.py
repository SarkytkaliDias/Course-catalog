"""Private account and public proof of course completion."""
from datetime import date, timezone
import re
from typing import Annotated, Literal

from fastapi import APIRouter, Query, Request, Response
from pydantic import Field, SecretStr, field_validator
from sqlalchemy import select, func
from starlette.concurrency import run_in_threadpool

from auth import AdminUser, CurrentUser, SessionDep
from avatars import receive_avatar, webp
from awards import learning_stats
from certificate_pdf import certificate_pdf
from config import settings
from models import Certificate, User
from realtime import end_sessions
from schemas import CamelModel, Slug
from security import password_hash
from services import required, ServiceError, Window, student_id

router = APIRouter(tags=["Profile and certificates"])
password_attempts = Window(5, 900)
uploads = Window(10, 60)
AVATAR_TYPES = ["image/jpeg", "image/png", "image/webp", "application/octet-stream"]
PRIVATE = {"Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff"}


class Changes(CamelModel):
    name: str = Field(min_length=2, max_length=120)
    bio: str = Field(max_length=280)
    avatar: Literal["initials", "fox", "owl", "frog", "bear", "cat", "rabbit"] | None = None

    @field_validator("name", "bio")
    @classmethod
    def plain(cls, value, info):
        if re.search(r"[\x00-\x08\x0b-\x1f\x7f\u202a-\u202e\u2066-\u2069]", value):
            raise ValueError("Remove control characters")
        if info.field_name == "name":
            value = " ".join(value.split())
            if len(value) < 2:
                raise ValueError("Enter at least two characters")
        return value.strip()


class Password(CamelModel):
    current_password: SecretStr = Field(min_length=1, max_length=128)
    new_password: SecretStr = Field(min_length=15, max_length=128)

    @field_validator("new_password")
    @classmethod
    def nonempty(cls, value):
        if not value.get_secret_value().strip():
            raise ValueError("Choose a nonblank password")
        return value


class Avatar(CamelModel):
    avatar: str
    avatar_version: int


class Profile(Avatar):
    name: str
    bio: str
    active_courses: int
    completed_courses: int
    completed_lessons: int
    total_lessons: int
    percent: int


class Proof(CamelModel):
    student_name: str
    course_title: str
    issued_on: date


class Receipt(Proof):
    code: str
    course_id: str | None
    revoked: bool


def profile(db, user):
    return Profile(name=user.student.name if user.student else user.admin_name, bio=user.bio,
                   avatar=user.avatar, avatar_version=user.avatar_version, **learning_stats(db, user.student_id))


@router.get("/account", response_model=Profile)
def my_profile(db: SessionDep, user: CurrentUser):
    return profile(db, user)


@router.put("/account", response_model=Profile)
def edit_profile(data: Changes, db: SessionDep, user: CurrentUser):
    row = required(db, User, user.id, True)
    if row.student:
        row.student.name = data.name
    else:
        row.admin_name = data.name
    row.bio = data.bio
    if data.avatar is not None and row.avatar != data.avatar:
        row.avatar = data.avatar
        row.avatar_data = None
        row.avatar_version += 1
    db.commit()
    return profile(db, row)


@router.put("/account/avatar", response_model=Avatar,
            openapi_extra={"requestBody": {"required": True, "content": {
                t: {"schema": {"type": "string", "format": "binary"}} for t in AVATAR_TYPES}}})
async def upload_avatar(request: Request, db: SessionDep, user: CurrentUser):
    uid, version = user.id, user.token_version
    uploads.take(uid)
    db.rollback()
    picture = await run_in_threadpool(webp, await receive_avatar(request))
    row = required(db, User, uid, True)
    if row.token_version != version:
        raise ServiceError("unauthorized")
    row.avatar_data = picture
    row.avatar = "custom"
    row.avatar_version += 1
    db.commit()
    return row


@router.get("/account/avatar", response_class=Response, responses={
    200: {"content": {"image/webp": {"schema": {"type": "string", "format": "binary"}}}}})
def my_avatar(user: CurrentUser):
    if user.avatar != "custom":
        raise ServiceError("avatar-not-found")
    return Response(user.avatar_data, media_type="image/webp", headers=PRIVATE)


@router.put("/account/password", status_code=204)
async def change_password(data: Password, db: SessionDep, user: CurrentUser):
    uid = user.id
    password_attempts.take(uid)
    old = data.current_password.get_secret_value()
    new = data.new_password.get_secret_value()
    previous_hash = user.password_hash
    db.rollback()
    if not await run_in_threadpool(password_hash.verify, old, previous_hash):
        raise ServiceError("forbidden", "The current password is incorrect.")
    if new == old:
        raise ServiceError("invalid-data", "Choose a different password.", field="newPassword")
    replacement = await run_in_threadpool(password_hash.hash, new)
    row = required(db, User, uid, True)
    if row.password_hash != previous_hash:
        raise ServiceError("unauthorized")
    row.password_hash = replacement
    row.token_version += 1
    db.commit()
    await end_sessions(uid)


def proof(row):
    return dict(student_name=row.student_name, course_title=row.course_title,
                issued_on=row.issued_at.astimezone(timezone.utc).date())


def receipt(row):
    return dict(**proof(row), code=row.code, course_id=row.course_id, revoked=row.revoked_at is not None)


def find(db, code, owner=None, revoke=False):
    if not re.fullmatch(r"[A-Za-z0-9_-]{22}", code):
        raise ServiceError("certificate-not-found")
    query = select(Certificate).where(Certificate.code == code)
    if owner is not None:
        query = query.where(Certificate.student_id == owner)
    if revoke:
        query = query.with_for_update()
    else:
        query = query.where(Certificate.revoked_at.is_(None))
    row = db.scalar(query)
    if not row:
        raise ServiceError("certificate-not-found")
    return row


@router.get("/account/certificates", response_model=list[Receipt])
def my_certificates(db: SessionDep, user: CurrentUser, course_id: Slug | None = None):
    query = select(Certificate).where(Certificate.student_id == student_id(user))
    if course_id:
        query = query.where(Certificate.course_id == course_id)
    return [receipt(c) for c in db.scalars(query.order_by(Certificate.issued_at.desc(), Certificate.code))]


@router.get("/admin/certificates", response_model=list[Receipt])
def issued_certificates(db: SessionDep, user: AdminUser, response: Response,
                        page: Annotated[int, Query(ge=1, le=2147483647)] = 1,
                        page_size: Annotated[int, Query(ge=1, le=100)] = 20):
    response.headers["X-Total-Count"] = str(db.scalar(select(func.count()).select_from(Certificate)))
    query = (select(Certificate).order_by(Certificate.issued_at.desc(), Certificate.code)
             .offset((page-1)*page_size).limit(page_size))
    return [receipt(c) for c in db.scalars(query)]


@router.delete("/certificates/{code}", status_code=204)
def revoke_certificate(code: str, db: SessionDep, user: AdminUser):
    row = find(db, code, revoke=True)
    if row.revoked_at is None:
        row.revoked_at = func.clock_timestamp()
        db.commit()


@router.get("/certificates/{code}", response_model=Proof)
def verify_certificate(code: str, db: SessionDep, response: Response):
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Robots-Tag"] = "noindex, nofollow"
    return proof(find(db, code))


@router.get("/certificates/{code}/pdf", response_class=Response, responses={
    200: {"content": {"application/pdf": {"schema": {"type": "string", "format": "binary"}}}}})
def download_certificate(code: str, db: SessionDep, user: CurrentUser):
    row = find(db, code, student_id(user))
    fields = proof(row)
    db.commit()
    pdf = certificate_pdf(fields["student_name"], fields["course_title"], fields["issued_on"],
                          code, settings.frontend_origin)
    headers = {**PRIVATE, "Content-Disposition": f'attachment; filename="NEXUS-{code}.pdf"'}
    return Response(pdf, media_type="application/pdf", headers=headers)
