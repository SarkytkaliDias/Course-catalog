"""Authenticated chat history and transactional, newline-delimited streaming."""
import asyncio
from datetime import datetime, timezone
import json
import re
from typing import Annotated, Literal

from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from pydantic import Field, StringConstraints, field_validator
from sqlalchemy import select, func
from starlette.concurrency import run_in_threadpool

from auth import CurrentUser, SessionDep
from config import settings as cfg
from db import SessionLocal
from models import Chat, ChatMessage, User, Course
from privacy import checked
import providers
from schemas import CamelModel, Positive
from services import ServiceError, Window, access_lesson
from teaching import topics, mock_answer

router = APIRouter(prefix="/chats", tags=["Tutor"])
generation = Window(10, 60)
creation = Window(20, 60)
ChatId = Annotated[int, Field(gt=0, le=2147483647)]
Provider = Literal["mock", "ollama", "openai", "openrouter"]


class Rename(CamelModel):
    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=90)]

    @field_validator("title")
    @classmethod
    def title_text(cls, value):
        return checked(value)


class NewChat(Rename):
    lesson_id: Positive | None = None


class Summary(Rename):
    id: int
    lesson_id: int | None
    updated_at: datetime


class Library(CamelModel):
    provider: Provider
    chats: list[Summary]


class Entry(CamelModel):
    id: int
    role: Literal["user", "assistant"]
    content: str
    created_at: datetime


class Conversation(Summary):
    messages: list[Entry]


class Options(CamelModel):
    language: Literal["auto", "en", "ru", "kk"] = "auto"
    provider: Provider = "mock"


class Question(Options):
    content: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]


def owned(db, uid, cid, lock=False):
    query = select(Chat).where(Chat.id == cid, Chat.owner_id == uid)
    chat = db.scalar(query.with_for_update() if lock else query)
    if chat is None:
        raise ServiceError("chat-not-found")
    return chat


@router.get("", response_model=Library)
def list_chats(db: SessionDep, user: CurrentUser):
    query = select(Chat).where(Chat.owner_id == user.id).order_by(Chat.updated_at.desc(), Chat.id.desc())
    return dict(provider=cfg.tutor_provider, chats=db.scalars(query).all())


@router.post("", response_model=Summary, status_code=201)
def create_chat(data: NewChat, db: SessionDep, user: CurrentUser):
    creation.take(user.id)
    if data.lesson_id:
        access_lesson(db, user, data.lesson_id)
    db.scalar(select(User.id).where(User.id == user.id).with_for_update())
    if db.scalar(select(func.count()).select_from(Chat).where(Chat.owner_id == user.id)) >= 100:
        raise ServiceError("chat-conflict", "Delete a chat before creating another.")
    chat = Chat(owner_id=user.id, **data.model_dump())
    db.add(chat)
    db.commit()
    return chat


@router.get("/{id}", response_model=Conversation)
def read_chat(id: ChatId, db: SessionDep, user: CurrentUser):
    chat = owned(db, user.id, id)
    rows = db.scalars(select(ChatMessage).where(ChatMessage.chat_id == id).order_by(ChatMessage.id))
    return Conversation(**Summary.model_validate(chat).model_dump(), messages=list(rows))


@router.put("/{id}", response_model=Summary)
def rename_chat(id: ChatId, data: Rename, db: SessionDep, user: CurrentUser):
    chat = owned(db, user.id, id, True)
    chat.title = data.title
    chat.updated_at = datetime.now(timezone.utc)
    db.commit()
    return chat


@router.delete("/{id}", status_code=204)
def delete_chat(id: ChatId, db: SessionDep, user: CurrentUser):
    db.delete(owned(db, user.id, id, True))
    db.commit()


def save(uid, cid, revision, question, answer, replace_id):
    # No pooled connection or row lock is held across inference.
    with SessionLocal() as db:
        chat = owned(db, uid, cid, True)
        if chat.revision != revision:
            raise ServiceError("chat-conflict")
        if chat.lesson_id:
            access_lesson(db, db.get(User, uid), chat.lesson_id)
        if replace_id:
            row = db.scalar(select(ChatMessage).where(ChatMessage.id == replace_id,
                            ChatMessage.chat_id == cid, ChatMessage.role == "assistant"))
            row.content = answer
            row.created_at = datetime.now(timezone.utc)
        else:
            db.add(ChatMessage(chat_id=cid, role="user", content=question))
            db.add(ChatMessage(chat_id=cid, role="assistant", content=answer))
        chat.revision += 1
        chat.updated_at = datetime.now(timezone.utc)
        db.commit()


def packet(**values):
    return json.dumps(values, ensure_ascii=False) + "\n"


async def emit(provider, turns, sample, ids, question, replace_id, allowed):
    answer = ""
    try:
        async with asyncio.timeout(20):
            async for part in providers.chunks(provider, turns, sample):
                if not isinstance(part, str) or "\x00" in part or len(answer)+len(part) > 8000:
                    raise providers.ProviderError(providers.INVALID)
                answer += part
                yield packet(delta=part)
        if not answer.strip():
            raise providers.ProviderError(providers.INVALID)
        answer = re.sub(r"\[([^\]\n]+)\]\(/courses/([a-z0-9-]+)\)",
                        lambda m: m[0] if m[2] in allowed else m[1], answer)
        await run_in_threadpool(save, *ids, question, answer, replace_id)
        yield packet(done=True)
    except providers.ProviderError as exc:
        yield packet(error=str(exc))
    except ServiceError:
        yield packet(error="The chat or lesson access changed. Reopen the conversation.")
    except Exception as exc:
        yield packet(error=providers.QUOTA if getattr(exc, "status_code", None) == 429 else providers.DOWN)


def respond(db, user, cid, data, retry=False):
    chat = owned(db, user.id, cid)
    lesson = access_lesson(db, user, chat.lesson_id) if chat.lesson_id else None
    providers.ready(data.provider)
    messages = select(ChatMessage).where(ChatMessage.chat_id == cid)
    recent = list(db.scalars(messages.order_by(ChatMessage.id.desc()).limit(8)))
    replace_id = None
    if retry:
        if len(recent) < 2 or recent[0].role != "assistant" or recent[1].role != "user":
            raise ServiceError("chat-conflict", "There is no response to regenerate.")
        replace_id, question = recent[0].id, recent[1].content
        recent = recent[2:]
    else:
        question = checked(data.content)
        if db.scalar(select(func.count(ChatMessage.id)).where(ChatMessage.chat_id == cid)) >= 100:
            raise ServiceError("chat-conflict", "Start a new chat to continue.")
    generation.take(user.id)
    history = []
    remaining = 6000
    for index in range(0, min(len(recent), 6), 2):
        pair = recent[index:index+2]
        remaining -= sum(len(m.content) for m in pair)
        if remaining < 0:
            break
        history = pair[::-1] + history
    previous = history[-2].content if history else ""
    records = {"courses": topics(db, question, lesson) or topics(db, previous, lesson)}
    if lesson:
        records["lesson"] = {"title": lesson.title, "notes": lesson.description[:700],
                             "course": db.get(Course, lesson.course_id).title}
    turns = providers.messages(history, question, data.language, records)
    sample = mock_answer(question, data.language, records) if data.provider == "mock" else ""
    ids = user.id, cid, chat.revision
    db.commit()
    events = emit(data.provider, turns, sample, ids, question, replace_id, {c["id"] for c in records["courses"]})
    return StreamingResponse(events, media_type="application/x-ndjson",
                             headers={"Cache-Control": "private, no-store, no-transform", "X-Accel-Buffering": "no"})


STREAM = {200: {"description": "UTF-8 NDJSON events: delta, then done or error",
                "content": {"application/x-ndjson": {"schema": {"type": "string"}}}}}


@router.post("/{id}/messages", response_class=StreamingResponse, responses=STREAM)
def send_message(id: ChatId, data: Question, db: SessionDep, user: CurrentUser):
    return respond(db, user, id, data)


@router.post("/{id}/regenerate", response_class=StreamingResponse, responses=STREAM)
def regenerate_answer(id: ChatId, data: Options, db: SessionDep, user: CurrentUser):
    return respond(db, user, id, data, retry=True)
