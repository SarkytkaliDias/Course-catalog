"""Small-catalog exact cosine search. No SDK import or network activity in mock mode."""
import hashlib
import json
import math
import re
import time
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select, func
from sqlalchemy.dialects.postgresql import insert

from config import settings as cfg
from models import Course, CourseEmbedding, Enrollment
from services import ServiceError, required
from problem import log
from privacy import checked
from schemas import Suggestions, Hit

PROMPT = (Path(__file__).parent / "prompts/advisor.md").read_text(encoding="utf8")
EMPTY = "There are no suitable courses in the catalog"
MOCK = cfg.ai_mode == "mock"
MODEL = "mock-advisor-v1" if MOCK else cfg.openai_model
EMBED = "mock-bow-v2" if MOCK else cfg.openai_embedding_model
D = cfg.embedding_dimensions
ALIASES = {"browser": "frontend", "interfaces": "react", "components": "react",
           "relational": "postgresql", "tables": "postgresql", "queries": "sql",
           "endpoints": "fastapi", "services": "backend", "server": "backend",
           "intrusion": "security", "defense": "security", "predictive": "machine",
           "models": "learning", "database": "postgresql", "databases": "postgresql"}
STOP = set("a on of an and the about how can do i in to my for what is are with learn course courses me".split())


def mock_vector(text):
    vec = [0.0] * D
    for word in re.findall(r"\w+", text.lower()):
        if word in STOP:
            continue
        digest = hashlib.sha256(ALIASES.get(word, word).encode()).digest()
        vec[int.from_bytes(digest[:4], "big") % D] += 1 if digest[4] & 1 else -1
    return vec


def cosine(a, b):
    dot = sum(x*y for x, y in zip(a, b, strict=True))
    return dot / (math.sqrt(sum(x*x for x in a)*sum(y*y for y in b)) or 1)


def ready():
    if not MOCK and not cfg.openai_api_key:
        raise ServiceError("ai-unavailable", "The AI service is not configured")


def call(model, operation):
    ready()
    start = time.monotonic()
    tokens = 0
    try:
        if MOCK:
            return operation(None)
        from openai import OpenAI
        with OpenAI(api_key=cfg.openai_api_key, base_url="https://api.openai.com/v1", max_retries=0, timeout=18.0) as client:
            result = operation(client)
            tokens = getattr(result.usage, "total_tokens", 0)
            return result
    except Exception:
        raise ServiceError("ai-unavailable", "AI is temporarily unavailable. Please try again later.") from None
    finally:
        log.info("AI model=%s ms=%d tokens=%s", model, (time.monotonic()-start)*1000, tokens)


def embed(text):
    if MOCK:
        return call(EMBED, lambda _: mock_vector(text))
    checked(text)
    result = call(EMBED, lambda client: client.embeddings.create(input=text, model=EMBED, dimensions=D))
    if not result.data or len(result.data[0].embedding) != D or not all(map(math.isfinite, result.data[0].embedding)):
        raise ServiceError("ai-unavailable")
    return result.data[0].embedding


def content(c):
    return "\n".join((c.title, c.description, c.level))


def digest(c):
    return hashlib.sha256(content(c).encode()).hexdigest()


def fresh(c, e):
    return e and e.model == EMBED and len(e.embedding) == D and e.content_hash == digest(c)


def index_one(db, cid):
    try:
        c = required(db, Course, cid)
        if fresh(c, db.get(CourseEmbedding, cid)):
            return False
        fingerprint = digest(c)
        vector = embed(content(c))
        if fingerprint != digest(required(db, Course, cid, True)):
            db.rollback()
            return False
        values = dict(content_hash=fingerprint, embedding=vector, model=EMBED, updated_at=func.now())
        db.execute(insert(CourseEmbedding).values(course_id=cid, **values)
                   .on_conflict_do_update(index_elements=["course_id"], set_=values))
        db.commit()
        return True
    except Exception:
        db.rollback()
        log.warning("Index update deferred. Run reindex.py when the service recovers.")
        return None


def rank(db, vector, n, exclude=None):
    stmt = select(Course, CourseEmbedding).join(CourseEmbedding, Course.id == CourseEmbedding.course_id)
    result = []
    for c, e in db.execute(stmt):
        if c.id == exclude or not fresh(c, e):
            continue
        score = cosine(vector, e.embedding)
        if exclude is not None or score >= cfg.search_min_score:
            result.append((c, Hit(course_id=c.id, title=c.title, score=round(score, 6))))
    return sorted(result, key=lambda pair: (-pair[1].score, pair[0].id))[:n]


def similar(db, cid, limit):
    course = required(db, Course, cid)
    e = db.get(CourseEmbedding, cid)
    if not fresh(course, e):
        return []
    return [hit for _, hit in rank(db, e.embedding, limit, cid)]


def public(c):
    return {k: getattr(c, k) for k in ("id", "title", "description", "credits", "level")}


def generate(task, text, courses, fallback, validator):
    payload = json.dumps(dict(task=task, input=text, courses=[public(c) for c in courses]), ensure_ascii=False)
    if not MOCK:
        checked(payload)
    for _ in range(2):
        if MOCK:
            raw = call(MODEL, lambda _: json.dumps(fallback()))
        else:
            raw = call(MODEL, lambda client: client.responses.create(
                model=MODEL, instructions=PROMPT, input=[{"role": "user", "content": payload}],
                max_output_tokens=900, text={"format": {"type": "json_object"}}, store=False)).output_text
        try:
            return validator(raw)
        except (ValueError, TypeError):
            continue
    raise ServiceError("ai-bad-response", "AI returned invalid data twice. Please retry.")


def recommend(db, user, text):
    ready()
    stmt = select(Course).order_by(Course.id)
    if user.student_id:
        stmt = stmt.where(Course.id.not_in(select(Enrollment.course_id).where(Enrollment.student_id == user.student_id)))
    courses = db.scalars(stmt).all()
    if not courses:
        raise ServiceError("invalid-data", "No eligible courses remain", field="interests")
    allowed = {c.id for c in courses}

    def mock():
        vector = mock_vector(text)
        ranked = sorted(courses, key=lambda c: -cosine(vector, mock_vector(content(c))))
        return {"recommendations": [{"courseId": c.id, "reason": f"Explore {c.title} at {c.level} level. {c.description}"[:300]}
                                    for c in ranked[:3]]}

    def validate(raw):
        data = Suggestions.model_validate_json(raw)
        ids = [r.course_id for r in data.recommendations]
        if len(ids) != len(set(ids)) or not set(ids) <= allowed:
            raise ValueError
        return {"recommendations": data.recommendations, "mode": cfg.ai_mode, "model": MODEL}
    return generate("recommend", text, courses, mock, validate)


class Grounded(BaseModel):
    model_config = ConfigDict(extra="forbid")
    answer: str = Field(min_length=1, max_length=4000)
    courseIds: list[str]


def ask(db, text):
    matches = rank(db, embed(text), 4)
    if not matches:
        return {"answer": EMPTY, "sources": []}
    courses = [c for c, _ in matches]

    def mock():
        first = courses[0]
        return {"answer": f"{first.title} covers this topic. {first.description}", "courseIds": [c.id for c in courses]}

    def validate(raw):
        data = Grounded.model_validate_json(raw)
        sources = [h for c, h in matches if c.id in data.courseIds]
        if set(data.courseIds) - {c.id for c in courses}:
            return {"answer": courses[0].description if sources and courses[0].id in data.courseIds else EMPTY,
                    "sources": sources}
        return {"answer": data.answer if sources else EMPTY, "sources": sources}
    return generate("ask", text, courses, mock, validate)
