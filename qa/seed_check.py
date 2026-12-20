"""Check a brand-new disposable development seed with the API dependencies."""
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "api"))
if not os.getenv("DATABASE_URL", "").split("?")[0].endswith(("/nexus_qa_fresh", "/nexus_qa_release")):
    raise SystemExit("Use a clean migrated database named nexus_qa_fresh")


def snapshot():
    from db import SessionLocal
    from config import settings
    from models import Course, Lesson, Student, User, Playback, LessonProgress, CourseEmbedding
    from sqlalchemy import select, func

    with SessionLocal() as db:
        tables = [Course, Student, User, Lesson, LessonProgress, Playback, CourseEmbedding]
        counts = [db.scalar(select(func.count()).select_from(table)) for table in tables]
        print("courses, students, logins, lessons, completions, resumes, vectors", counts)
        assert counts == [22, 8, 4, 40, 1, 1, 22]
        rows = db.scalars(select(Lesson)).all()
        assert sum(row.is_preview for row in rows) == 13
        assert sum(bool(row.resources) for row in rows) == 30
        assert any("https://www.youtube.com/channel/UCkIccKaHDGA8lYVmUerLhag" in row.resources for row in rows)
        names = set(settings.video_dir.iterdir())
        assert {settings.video_dir / row.video_key for row in rows} == names
        for row in rows:
            file = settings.video_dir / row.video_key
            assert file.stat().st_size == row.video_size and file.read_bytes()[4:8] == b"ftyp"
        return names


if __name__ == "__main__":
    import ai
    import bootstrap
    from db import SessionLocal

    assert not bootstrap.cfg.production and ai.MOCK
    bootstrap.bootstrap()
    original = snapshot()
    bootstrap.bootstrap()
    assert original == snapshot()
    print("ok second seed, unchanged media keys, 13 previews and 30 lessons with resources")
    with SessionLocal() as db:
        for query in ("browser interfaces", "tables queries", "services endpoints", "intrusion defense",
                      "arctic penguin migration"):
            print(query, [(c.id, h.score) for c, h in ai.rank(db, ai.mock_vector(query), 4)])
