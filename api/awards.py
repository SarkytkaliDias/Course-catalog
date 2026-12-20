"""Completion snapshots are created in the same transaction as the qualifying change."""
import secrets

from sqlalchemy import and_, func, select
from sqlalchemy.dialects.postgresql import insert
from models import Certificate, Course, Enrollment, Lesson, LessonProgress, Student


def published_totals():
    return (select(Enrollment.student_id, Enrollment.course_id,
                   func.count(Lesson.id).label("total"),
                   func.count(LessonProgress.lesson_id).label("done"))
            .select_from(Enrollment)
            .outerjoin(Lesson, and_(Lesson.course_id == Enrollment.course_id,
                                    Lesson.video_key.is_not(None)))
            .outerjoin(LessonProgress, and_(LessonProgress.lesson_id == Lesson.id,
                                            LessonProgress.student_id == Enrollment.student_id))
            .group_by(Enrollment.student_id, Enrollment.course_id))


def learning_stats(db, sid):
    rows = db.execute(published_totals().where(Enrollment.student_id == sid)).all() if sid else []
    total = sum(row.total for row in rows)
    done = sum(row.done for row in rows)
    completed = sum(row.total > 0 and row.total == row.done for row in rows)
    return dict(active_courses=len(rows) - completed, completed_courses=completed, completed_lessons=done,
                total_lessons=total, percent=done * 100 // total if total else 0)


def issue_completed(db, cid=None, sid=None):
    """Covers new completions, re-enrollment, lesson removal and pre-0006 installations."""
    db.flush()
    counts = published_totals()
    if cid is not None:
        counts = counts.where(Enrollment.course_id == cid)
    if sid is not None:
        counts = counts.where(Enrollment.student_id == sid)
    pairs = counts.subquery()
    eligible = (select(pairs.c.student_id, pairs.c.course_id, Student.name, Course.title)
                .select_from(pairs)
                .join(Student, Student.id == pairs.c.student_id)
                .join(Course, Course.id == pairs.c.course_id)
                .outerjoin(Certificate, and_(Certificate.student_id == pairs.c.student_id,
                                             Certificate.course_id == pairs.c.course_id))
                .where(Certificate.code.is_(None), pairs.c.total > 0, pairs.c.done == pairs.c.total))
    # A revoked certificate is still a row. The unique pair protects against retries and races.
    batch = [dict(code=secrets.token_urlsafe(16), student_id=student, course_id=course,
                  student_name=name, course_title=title) for student, course, name, title in db.execute(eligible)]
    if batch:
        db.execute(insert(Certificate).on_conflict_do_nothing(index_elements=["student_id", "course_id"]), batch)
