"""Seed once in development. A persistent mode marker prevents accidental demo promotion."""
from pathlib import Path
from uuid import uuid4
import shutil
import json
from sqlalchemy import func, select
from db import SessionLocal
from models import Installation, Student, Course, Enrollment, User, Lesson, LessonProgress, Playback
from security import password_hash
from config import settings as cfg
from reindex import reindex
from awards import issue_completed
from schemas import StudentIn, LessonIn

COURSES = [
    ("modern-frontend", "Modern Frontend: React & Next.js", "Build interactive components with React 19, Server Components and the App Router. Connect a responsive frontend to a typed API.", 5, False, 124, "intermediate"),
    ("backend-fastapi", "Backend Foundations: FastAPI", "Design async REST APIs in Python with FastAPI and Pydantic. Build a backend that validates data and handles errors.", 5, False, 109, "intermediate"),
    ("databases-postgresql", "Relational Databases: PostgreSQL", "Design schemas, write SQL and manage PostgreSQL migrations with SQLAlchemy and Alembic.", 5, False, 98, "intermediate"),
    ("api-design", "API Design: REST vs GraphQL", "Compare REST and GraphQL in one hands-on project. Plan resources, mutations and pagination.", 4, True, 71, "beginner"),
    ("web-security", "Web Security Essentials", "Defend web applications against XSS, CSRF and SQL injection. Practice JWT validation and access control.", 4, False, 84, "intermediate"),
    ("ai-integration", "AI & LLM Integration", "Connect an app to the OpenAI API, validate model output and build a grounded AI assistant.", 5, True, 89, "beginner"),
    ("design-systems", "Design Systems for the Web", "Translate typography, color and spacing into reusable UI patterns. Test accessibility with keyboard navigation.", 3, True, 64, "beginner"),
    ("machine-learning", "Applied Machine Learning", "Train and evaluate classification algorithms in Python. Compare learning curves on real datasets.", 6, True, 81, "advanced"),
    ("cloud-systems", "Cloud Infrastructure", "Package applications with Docker and design resilient cloud deployments with a release pipeline.", 5, False, 46, "advanced"),
    ("algorithms", "Algorithms & Complexity", "Analyze time complexity, graph traversal and dynamic programming using practical problems.", 6, False, 73, "advanced"),
    ("creative-coding", "Creative Coding with WebGL", "Use geometry, light and shaders to build interactive 3D scenes in JavaScript.", 4, True, 61, "intermediate"),
    ("data-visualization", "Data Visualization", "Explore a dataset, choose appropriate charts and explain patterns in data through visual storytelling.", 3, True, 47, "beginner"),
]
LESSONS = [
    ["The component tree", "Server and client boundaries", "Build a dynamic route", "Submit a form"],
    ["Your first FastAPI route", "Validate a request", "Handle API errors"],
    ["Design a schema", "Write a join", "Apply a migration"],
]
NAMES = ["Aigerim Sadykova", "Daniyar Bekov", "Asel Omarova", "Dana Ali", "Azat Kim", "Mira Lee", "Arman Isa", "Sara Li"]
DEMO = "nexus-local-class"
ADMIN = "nexus-local-admin"


def bootstrap():
    cfg.video_dir.mkdir(parents=True, exist_ok=True)
    created = []
    with SessionLocal() as db:
        db.execute(select(func.pg_advisory_xact_lock(9182026)))
        install = db.get(Installation, 1)
        if install and install.mode != cfg.env:
            raise SystemExit("Use a separate, clean database and video volume for each ENV.")
        if not install:
            if cfg.production and db.scalar(select(User.id).limit(1)):
                raise SystemExit("Production requires an unseeded database on first launch.")
            install = Installation(id=1, mode=cfg.env)
            db.add(install)
            if cfg.production:
                if not 15 <= len(cfg.admin_password) <= 128 or cfg.admin_password in (DEMO, ADMIN):
                    raise SystemExit("Set a unique ADMIN_PASSWORD (15-128 characters).")
                email = StudentIn.valid_email(cfg.admin_email)
                db.add(User(email=email, role="admin", password_hash=password_hash.hash(cfg.admin_password)))
                db.commit()
        if not cfg.production and not install.tracks_loaded:
            try:
                if install in db.new:
                    seed(db, created)
                add_tracks(db, created)
                install.tracks_loaded = True
                db.commit()
            except BaseException:
                for path in created:
                    path.unlink(missing_ok=True)
                raise
        issue_completed(db)
        db.commit()
    if cfg.ai_mode == "mock":
        reindex()


def add_tracks(db, created):
    directory = Path(__file__).parent / "seed"
    for track in json.loads((directory / "tracks.json").read_text(encoding="utf8")):
        cid = track["id"]
        if db.get(Course, cid):
            continue  # never attach demo lessons to an existing instructor's course
        db.add(Course(id=cid, title=track["title"], description=track["description"],
                      credits=3, is_elective=True, level=track["level"]))
        db.flush()
        for n, item in enumerate(track["lessons"], 1):
            data = LessonIn(title=item["title"], position=n, is_preview=n == 1, duration_seconds=18,
                            description=item["idea"] + " Practice: " + item["practice"],
                            resources=[track["resource"]])
            key = str(uuid4()) + ".mp4"
            dest = cfg.video_dir / key
            created.append(dest)
            shutil.copyfile(directory / "clips" / f"{cid}-{n}.mp4", dest)
            db.add(Lesson(course_id=cid, video_key=key, video_type="mp4",
                          video_size=dest.stat().st_size, **data.model_dump()))


def seed(db, created):
    for cid, title, desc, credits, elective, likes, level in COURSES:
        if not db.get(Course, cid):
            db.add(Course(id=cid, title=title, description=desc, credits=credits,
                          is_elective=elective, likes=likes, level=level))
    students = []
    for i, name in enumerate(NAMES):
        email = name.split()[0].lower() + "@example.com"
        student = db.scalar(select(Student).where(Student.email == email))
        if not student:
            student = Student(email=email, name=name)
            db.add(student)
            db.flush()
        students.append(student.id)
        if i < 3 and not db.scalar(select(User.id).where(User.email == email)):
            db.add(User(email=email, role="student", student_id=student.id, password_hash=password_hash.hash(DEMO)))
    if not db.scalar(select(User.id).where(User.email == "admin@example.com")):
        db.add(User(email="admin@example.com", role="admin", password_hash=password_hash.hash(ADMIN)))
    for student_index, course_index in [(0, 0), (0, 5), (1, 0), (1, 1), (1, 5), (2, 5)]:
        sid, cid = students[student_index], COURSES[course_index][0]
        if not db.scalar(select(Enrollment.id).where(Enrollment.student_id == sid, Enrollment.course_id == cid)):
            db.add(Enrollment(student_id=sid, course_id=cid))
    for i, titles in enumerate(LESSONS):
        for position, title in enumerate(titles, 1):
            key = str(uuid4()) + ".mp4"
            dest = cfg.video_dir / key
            created.append(dest)
            shutil.copyfile(Path(__file__).parent / "seed/sample.mp4", dest)
            lesson = Lesson(course_id=COURSES[i][0], position=position, title=title, is_preview=position == 1,
                            description=f"{title}. {COURSES[i][2]} This short sample lets you test seeking and completion.",
                            video_key=key, video_size=dest.stat().st_size, video_type="mp4", duration_seconds=8)
            db.add(lesson)
            db.flush()
            if i == 0 and position == 1:
                db.add(LessonProgress(student_id=students[0], lesson_id=lesson.id))
            if i == 0 and position == 2:
                db.add(Playback(student_id=students[0], lesson_id=lesson.id, position_seconds=3))


if __name__ == "__main__":
    bootstrap()
