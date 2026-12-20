"""Shared domain rules for REST and GraphQL. Transactions end before events are sent."""
import math
import time
from collections import defaultdict, deque
from threading import RLock

from sqlalchemy import select, delete, update, func, and_
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import IntegrityError

from models import (Course, Student, User, Enrollment, Lesson, LessonProgress,
                    Playback, Favorite)
from schemas import Progress, CourseOut
from awards import issue_completed
from security import DUMMY_HASH, password_hash


class ServiceError(Exception):
    def __init__(self, code, message=None, retry=None, field=None):
        self.code = code
        self.message = message or code.replace("-", " ").capitalize()
        self.retry = retry
        self.field = field
        super().__init__(self.message)


def commit(db, deleting=False, completion=None):
    try:
        if completion is not None:
            issue_completed(db, *completion)
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        codes = {
            "students_email_key": "email-taken", "users_email_key": "email-taken",
            "enrollments_course_id_student_id_key": "already-enrolled",
            "enrollments_course_id_fkey": "course-has-enrollments" if deleting else "course-not-found",
            "enrollments_student_id_fkey": "student-not-found",
            "courses_pkey": "course-id-taken", "lessons_course_id_fkey": "course-not-found",
        }
        code = codes.get(exc.orig.diag.constraint_name)
        if not code:
            raise
        raise ServiceError(code) from None


def required(db, cls, key, lock=False):
    obj = db.get(cls, key, with_for_update=True if lock else None, populate_existing=lock)
    if obj is None:
        raise ServiceError(cls.__name__.lower() + "-not-found")
    return obj


def can_access_student(user, student_id):
    return user is not None and (user.role == "admin" or user.student_id == student_id)


def owner(user, student_id):
    if not can_access_student(user, student_id):
        raise ServiceError("forbidden")


def student_id(user):
    if user.role != "student" or user.student_id is None:
        raise ServiceError("forbidden")
    return user.student_id


def create_student(db, data, register=False):
    if db.scalar(select(User.id).where(User.email == data.email)):
        raise ServiceError("email-taken")
    student = Student(name=data.name, email=data.email)
    db.add(student)
    if register:
        user = User(email=data.email, role="student", student=student,
                    password_hash=password_hash.hash(data.password))
        db.add(user)
    commit(db)
    return user if register else student


class Window:
    def __init__(self, n, seconds):
        self.n, self.seconds = n, seconds
        self.hits = defaultdict(deque)
        self.lock = RLock()

    def take(self, key):
        with self.lock:
            now = time.monotonic()
            q = self.hits[key]
            while q and q[0] <= now - self.seconds:
                q.popleft()
            if len(q) >= self.n:
                raise ServiceError("rate-limited", "Try again later", max(1, math.ceil(q[0]+self.seconds-now)))
            q.append(now)
            if len(self.hits) > 2048:
                for k in list(self.hits):
                    if not self.hits[k] or self.hits[k][-1] <= now-self.seconds:
                        del self.hits[k]
            return now


attempts = Window(5, 900)
ai_budget = Window(10, 60)


def authenticate(db, email, password):
    stamp = attempts.take(email)
    user = db.scalar(select(User).where(User.email == email))
    valid = password_hash.verify(password[:129], user.password_hash if user else DUMMY_HASH)
    if not (valid and user):
        raise ServiceError("unauthorized", "Incorrect email or password")
    with attempts.lock:
        if stamp in attempts.hits[email]:
            attempts.hits[email].remove(stamp)
    return user


def catalog(db, cid=None, elective=None, level=None, sort="popular", page=1, size=20, favorites=None):
    lessons = (select(Lesson.course_id, func.count().label("n"), func.sum(Lesson.duration_seconds).label("seconds"))
               .where(Lesson.video_key.is_not(None)).group_by(Lesson.course_id).subquery())
    members = (select(Enrollment.course_id, func.count().label("n"))
               .group_by(Enrollment.course_id).subquery())
    where = []
    if cid is not None:
        where.append(Course.id == cid)
    if elective is not None:
        where.append(Course.is_elective == elective)
    if level:
        where.append(Course.level == level)
    if favorites is not None:
        where.append(Course.id.in_(select(Favorite.course_id).where(Favorite.student_id == favorites)))
    total = db.scalar(select(func.count()).select_from(Course).where(*where)) if cid is None else 1
    stmt = (select(Course, lessons.c.n, lessons.c.seconds, members.c.n)
            .outerjoin(lessons, lessons.c.course_id == Course.id)
            .outerjoin(members, members.c.course_id == Course.id)
            .where(*where).order_by(Course.title if sort == "title" else Course.likes.desc(), Course.id)
            .offset((page-1)*size).limit(size))
    rows = [CourseOut(id=c.id, title=c.title, description=c.description, credits=c.credits,
                      level=c.level, is_elective=c.is_elective, likes=c.likes,
                      lessons_count=n or 0, duration_seconds=seconds or 0, enrolled_count=students or 0)
            for c, n, seconds, students in db.execute(stmt)]
    if cid is not None and not rows:
        raise ServiceError("course-not-found")
    return rows, total


def course(db, cid):
    return catalog(db, cid)[0][0]


def save_course(db, data, cid=None):
    if cid is None:
        obj = Course(**data.model_dump())
        db.add(obj)
    else:
        obj = required(db, Course, cid, True)
        for k, v in data.model_dump().items():
            setattr(obj, k, v)
    commit(db)
    return obj


def delete_course(db, cid):
    obj = required(db, Course, cid, True)
    lessons = db.scalars(select(Lesson).where(Lesson.course_id == cid).with_for_update()).all()
    keys = [row.video_key for row in lessons if row.video_key]
    db.delete(obj)
    commit(db, deleting=True)
    return keys


def like_course(db, cid):
    obj = db.scalar(update(Course).where(Course.id == cid).values(likes=Course.likes + 1).returning(Course))
    if not obj:
        raise ServiceError("course-not-found")
    commit(db)
    return obj


def enroll(db, course_id, sid, user):
    owner(user, sid)
    obj = Enrollment(course_id=course_id, student_id=sid)
    db.add(obj)
    commit(db, completion=(course_id, sid))
    return obj


def cancel(db, user, eid):
    obj = required(db, Enrollment, eid, True)
    owner(user, obj.student_id)
    db.delete(obj)
    commit(db)
    return obj.course_id


def enrolled(db, user, cid):
    return user.student_id is not None and db.scalar(select(Enrollment.id).where(
        Enrollment.student_id == user.student_id, Enrollment.course_id == cid)) is not None


def enrollment_count(db, cid):
    return db.scalar(select(func.count()).select_from(Enrollment).where(Enrollment.course_id == cid))


def favorite(db, user, cid, add):
    sid = student_id(user)
    required(db, Course, cid, True)
    if add:
        db.execute(insert(Favorite).values(student_id=sid, course_id=cid).on_conflict_do_nothing())
    else:
        db.execute(delete(Favorite).where(Favorite.student_id == sid, Favorite.course_id == cid))
    commit(db)


def lessons_for(db, ids, admin=False):
    q = select(Lesson).where(Lesson.course_id.in_(ids)).order_by(Lesson.position, Lesson.id)
    if not admin:
        q = q.where(Lesson.video_key.is_not(None))
    result = defaultdict(list)
    for row in db.scalars(q):
        result[row.course_id].append(row)
    return result


def access_lesson(db, user, lid, learning=False):
    lesson = required(db, Lesson, lid, learning)
    if user.role != "admin" and not lesson.video_key:
        raise ServiceError("lesson-not-found")
    if learning:
        student_id(user)
    elif user.role == "admin" or lesson.is_preview:
        return lesson
    if not enrolled(db, user, lesson.course_id):
        raise ServiceError("forbidden")
    return lesson


def save_lesson(db, data, cid=None, lid=None):
    if lid is None:
        required(db, Course, cid, True)
        row = Lesson(course_id=cid)
        db.add(row)
    else:
        row = required(db, Lesson, lid, True)
    with db.no_autoflush:
        for k, v in data.model_dump(exclude_none=True).items():
            setattr(row, k, v)
        if row.position is None:
            last = db.scalar(select(func.max(Lesson.position)).where(Lesson.course_id == cid))
            if last == 2147483647:
                raise ServiceError("invalid-data", "Choose an explicit position", field="position")
            row.position = (last or 0) + 1
        if lid:
            db.execute(update(Playback).where(Playback.lesson_id == lid,
                       Playback.position_seconds > row.duration_seconds).values(position_seconds=row.duration_seconds))
    commit(db)
    return row


def lock_curriculum(db, lid):
    # Lock parent first, consistent with delete_course. Two final marks must see one another.
    cid = db.scalar(select(Lesson.course_id).where(Lesson.id == lid))
    if not cid or db.scalar(select(Course.id).where(Course.id == cid).with_for_update()) is None:
        raise ServiceError("lesson-not-found")


def delete_lesson(db, lid):
    lock_curriculum(db, lid)
    lesson = required(db, Lesson, lid, True)
    db.delete(lesson)
    commit(db, completion=(lesson.course_id,))
    return lesson


def progress_batch(db, keys, viewer):
    # One query for all enrolled student/course pairs. Only the owner receives a seek position.
    stmt = (select(Enrollment.student_id, Lesson, LessonProgress.completed_at,
                   Playback.position_seconds, Playback.updated_at)
            .select_from(Enrollment).join(Lesson, Enrollment.course_id == Lesson.course_id)
            .outerjoin(LessonProgress, and_(LessonProgress.lesson_id == Lesson.id,
                       LessonProgress.student_id == Enrollment.student_id))
            .outerjoin(Playback, and_(Playback.lesson_id == Lesson.id, Playback.student_id == Enrollment.student_id,
                       Playback.student_id == viewer))
            .where(Lesson.video_key.is_not(None), Enrollment.student_id.in_({s for s, c in keys}),
                   Enrollment.course_id.in_({c for s, c in keys})).order_by(Lesson.position, Lesson.id))
    result = defaultdict(Progress)
    last = {}
    for sid, lesson, done, pos, at in db.execute(stmt):
        key = (sid, lesson.course_id)
        p = result[key]
        p.total_lessons += 1
        if done:
            p.completed_lesson_ids.append(lesson.id)
            p.completed_lessons += 1
        elif p.next_lesson_id is None:
            p.next_lesson_id = lesson.id
        if at and (key not in last or at > last[key]):
            last[key] = at
            p.resume_lesson_id = lesson.id if not done and 0 < pos < lesson.duration_seconds else None
            p.position_seconds = pos if p.resume_lesson_id else 0
        p.percent = p.completed_lessons * 100 // p.total_lessons
    return [result[k] for k in keys]


def progress(db, user, cid):
    required(db, Course, cid)
    if user.role == "admin" or not user.student_id:
        return Progress()
    return progress_batch(db, [(user.student_id, cid)], user.student_id)[0]


def mark(db, user, lid, completed):
    lock_curriculum(db, lid)
    lesson = access_lesson(db, user, lid, True)
    sid = user.student_id
    if completed:
        db.execute(insert(LessonProgress).values(student_id=sid, lesson_id=lid).on_conflict_do_nothing())
    else:
        db.execute(delete(LessonProgress).where(LessonProgress.student_id == sid, LessonProgress.lesson_id == lid))
    commit(db, completion=(lesson.course_id, sid) if completed else None)
    return progress(db, user, lesson.course_id)


def playback(db, user, lid, seconds=None):
    lesson = access_lesson(db, user, lid, True)
    sid = user.student_id
    if seconds is None:
        return db.scalar(select(Playback.position_seconds).where(Playback.student_id == sid, Playback.lesson_id == lid)) or 0
    if seconds > lesson.duration_seconds:
        raise ServiceError("invalid-data", "Position exceeds lesson duration", field="positionSeconds")
    db.execute(insert(Playback).values(student_id=sid, lesson_id=lid, position_seconds=seconds)
               .on_conflict_do_update(index_elements=["student_id", "lesson_id"],
                                      set_={"position_seconds": seconds, "updated_at": func.clock_timestamp()}))
    commit(db)
    return seconds
