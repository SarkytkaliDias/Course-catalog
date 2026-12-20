"""Login and permission checks: FastAPI dependencies and the /auth/login route."""

import re
from typing import Annotated

import jwt
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from config import settings
import services
from sqlalchemy.orm import Session

from db import get_db
from models import User
from schemas import Token, Register
from security import create_access_token, read_access_token

SessionDep = Annotated[Session, Depends(get_db)]
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login", auto_error=False)
router = APIRouter(prefix="/auth", tags=["auth"])


def unauthorized(detail: str) -> HTTPException:
    return HTTPException(401, detail, headers={"WWW-Authenticate": "Bearer"})


def issue(user):
    return Token(access_token=create_access_token(user.id, user.token_version), expires_in=settings.access_token_minutes * 60)


@router.post("/register", response_model=Token, status_code=201)
def register(data: Register, db: SessionDep):
    return issue(services.create_student(db, data, True))


@router.post("/login", response_model=Token)
def login(request: Request, form: Annotated[OAuth2PasswordRequestForm, Depends()], db: SessionDep):
    email = form.username.strip().lower()
    request.state.actor = email[:254] if re.fullmatch(r"[a-z0-9.+_-]+@[a-z0-9.-]+", email) else "invalid-email"
    return issue(services.authenticate(db, email, form.password))


def get_optional_user(
    request: Request, token: Annotated[str | None, Depends(oauth2_scheme)], db: SessionDep
) -> User | None:
    if token is None:
        return None
    try:
        user_id, version = read_access_token(token)
    except jwt.InvalidTokenError:
        raise unauthorized("Invalid or expired token") from None
    user = db.get(User, user_id)
    if user is None or user.token_version != version:
        raise unauthorized("Invalid or expired token")
    request.state.actor = user.id
    return user


def get_current_user(user: Annotated[User | None, Depends(get_optional_user)]) -> User:
    if user is None:
        raise unauthorized("Not authenticated")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def require_admin(user: CurrentUser) -> User:
    if user.role != "admin":
        raise HTTPException(403, "Admin role required")
    return user


AdminUser = Annotated[User, Depends(require_admin)]


