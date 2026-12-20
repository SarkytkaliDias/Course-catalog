from http import HTTPStatus
import logging
import sys
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException
from sqlalchemy.exc import OperationalError, InterfaceError, TimeoutError
from services import ServiceError

logging.basicConfig(stream=sys.stdout, level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("nexus")
for name in ("httpx", "httpcore", "openai", "strawberry.execution", "sqlalchemy.engine"):
    logging.getLogger(name).disabled = True

STATUS = {"unsupported-avatar": 415, "avatar-too-large": 413, "chat-conflict": 409, "email-taken": 409, "course-id-taken": 409, "course-has-enrollments": 409,
          "already-enrolled": 409, "unauthorized": 401, "forbidden": 403,
          "invalid-data": 422, "rate-limited": 429, "ai-bad-response": 502, "ai-unavailable": 503,
          "unsupported-video-type": 415, "video-too-large": 413}


def problem(request, status, code=None, detail=None, headers=None, errors=None):
    title = HTTPStatus(status).phrase
    code = code or title.lower().replace(" ", "-")
    if status in (401, 403, 429):
        log.warning("refused status=%s actor=%s", status, getattr(request.state, "actor", "guest"))
    body = dict(type="https://example.com/problems/" + code, status=status, title=title,
                instance=request.url.path, detail=detail or title)
    if status == 422:
        body["errors"] = errors or [{"field": "body", "message": body["detail"]}]
    if status == 401:
        headers = {"WWW-Authenticate": "Bearer"}
    return JSONResponse(body, status, headers=headers, media_type="application/problem+json")


def install(app):
    @app.exception_handler(ServiceError)
    async def domain(request, exc):
        status = 404 if exc.code.endswith("-not-found") else STATUS.get(exc.code, 500)
        fields = [{"field": exc.field, "message": exc.message}] if exc.field else None
        headers = {"Retry-After": str(exc.retry)} if exc.retry else None
        return problem(request, status, exc.code, exc.message, headers, fields)

    @app.exception_handler(RequestValidationError)
    async def invalid(request, exc):
        fields = [{"field": str(e["loc"][-1]), "message": e["msg"]} for e in exc.errors()]
        return problem(request, 422, "validation-error", "Check the highlighted fields", errors=fields)

    @app.exception_handler(HTTPException)
    async def http(request, exc):
        return problem(request, exc.status_code, detail=str(exc.detail), headers=exc.headers)

    @app.middleware("http")
    async def unavailable(request, call_next):
        try:
            return await call_next(request)
        except (OperationalError, InterfaceError, TimeoutError):
            log.warning("Database unavailable")
            return problem(request, 503, "database-unavailable")
        except Exception as exc:
            log.error("Request failed: %s", type(exc).__name__)
            return problem(request, 500)
