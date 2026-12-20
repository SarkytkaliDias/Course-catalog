"""Exercise a real 0005 seed and migrate in a fresh, local, disposable database."""
import os
from pathlib import Path
import subprocess
import sys
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

api = Path(__file__).resolve().parents[1] / "api"
previous = Path(sys.argv[1]).resolve()
url = make_url(os.environ["DATABASE_URL"])
if (url.host not in ("localhost", "127.0.0.1") or url.database != "nexus_qa_upgrade"
        or os.getenv("ENV") != "development" or os.getenv("AI_MODE") != "mock"):
    raise SystemExit("Use a fresh local nexus_qa_upgrade, development and mock.")
media = Path(os.environ["VIDEO_DIR"]).resolve()
if not Path(os.environ["VIDEO_DIR"]).is_absolute() or (media.exists() and any(media.iterdir())):
    raise SystemExit("Set VIDEO_DIR to a new absolute path.")
engine = create_engine(url)
with engine.connect() as db:
    if db.scalar(text("SELECT to_regclass('public.alembic_version')")):
        raise SystemExit("Test requires an empty database.")


def run(path, *args):
    subprocess.run([sys.executable, *args], cwd=path, check=True)


def snapshot(db):
    return [db.execute(text("SELECT * FROM " + table + " ORDER BY 1,2")).all()
            for table in ("courses", "lessons", "students", "enrollments", "lesson_progress",
                          "playback", "chats", "chat_messages", "favorites")] + [db.execute(text(
                              "SELECT id,email,password_hash,role,student_id FROM users ORDER BY id")).all()]


run(previous, "-m", "alembic", "upgrade", "head")
run(previous, "bootstrap.py")
with engine.begin() as db:
    assert db.scalar(text("SELECT version_num FROM alembic_version")) == "0005"
    db.execute(text("""INSERT INTO lesson_progress (student_id,lesson_id)
        SELECT 1,id FROM lessons WHERE course_id='modern-frontend' AND video_key IS NOT NULL
        ON CONFLICT DO NOTHING"""))
    db.execute(text("INSERT INTO chats (owner_id,title) VALUES (1,'Upgrade rehearsal')"))
    db.execute(text("INSERT INTO chat_messages (chat_id,role,content) VALUES (1,'user','Explain React')"))
    db.execute(text("INSERT INTO favorites (student_id,course_id) VALUES (1,'backend-fastapi')"))
    before = snapshot(db)
    files = set(media.iterdir())
    assert len(files) == 40
print("ok 0005 with 40 existing lessons, one fully completed course", flush=True)
run(api, "-m", "alembic", "upgrade", "head")
run(api, "bootstrap.py")
run(api, "-m", "alembic", "check")
with engine.begin() as db:
    assert db.scalar(text("SELECT version_num FROM alembic_version")) == "0006"
    assert snapshot(db) == before and files == set(media.iterdir())
    assert db.scalar(text("SELECT count(*) FROM users WHERE avatar='initials' AND token_version=0")) == 4
    code, course, sid = db.execute(text("SELECT code,course_id,student_id FROM certificates")).one()
    assert (course, sid) == ("modern-frontend", 1)
print("ok 0006 preserved source data and media keys, issued one eligible award", flush=True)
run(api, "bootstrap.py")
with engine.begin() as db:
    assert db.execute(text("SELECT code, revoked_at FROM certificates")).one() == (code, None)
    db.execute(text("UPDATE certificates SET revoked_at=clock_timestamp()"))
run(api, "bootstrap.py")
with engine.begin() as db:
    assert db.execute(text("SELECT code, revoked_at IS NOT NULL FROM certificates")).one() == (code, True)
    assert snapshot(db) == before and files == set(media.iterdir())
print("ok two more boots preserved the original code, revocation and progress")
