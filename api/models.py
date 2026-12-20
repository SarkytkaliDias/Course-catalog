from datetime import datetime

from sqlalchemy import (
    ARRAY, REAL, Index, Text, LargeBinary,
    BigInteger,
    CheckConstraint,
    ForeignKey,
    Identity,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from db import Base


class Course(Base):
    __tablename__ = "courses"
    __table_args__ = (
        CheckConstraint("id ~ '^[a-z0-9]+(-[a-z0-9]+)*$' AND char_length(id)<=64", name="slug"),
        CheckConstraint("level IN ('beginner','intermediate','advanced')", name="level"),
        CheckConstraint("char_length(title) BETWEEN 3 AND 120 AND char_length(description)<=2000", name="content"),
        Index(None, "level"), Index(None, "is_elective"), Index(None, "title"), Index(None, "likes"),
        CheckConstraint("credits > 0", name="credits"),
        CheckConstraint("likes >= 0", name="likes"),
    )

    id: Mapped[str] = mapped_column(primary_key=True)
    title: Mapped[str]
    description: Mapped[str]
    credits: Mapped[int]
    is_elective: Mapped[bool] = mapped_column(server_default=text("false"))
    likes: Mapped[int] = mapped_column(server_default=text("0"))
    level: Mapped[str]

    enrollments: Mapped[list["Enrollment"]] = relationship(
        back_populates="course", passive_deletes=True
    )


class Student(Base):
    __tablename__ = "students"
    __table_args__ = (
        CheckConstraint("char_length(name) >= 2", name="name"),
    )

    id: Mapped[int] = mapped_column(
        BigInteger, Identity(always=True), primary_key=True
    )
    name: Mapped[str]
    email: Mapped[str] = mapped_column(unique=True)

    enrollments: Mapped[list["Enrollment"]] = relationship(
        back_populates="student", passive_deletes=True
    )


class Enrollment(Base):
    __tablename__ = "enrollments"
    __table_args__ = (
        UniqueConstraint("course_id", "student_id"),
    )

    id: Mapped[int] = mapped_column(
        BigInteger, Identity(always=True), primary_key=True
    )
    course_id: Mapped[str] = mapped_column(
        ForeignKey("courses.id", ondelete="RESTRICT")
    )
    student_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("students.id", ondelete="CASCADE"),
        index=True,
    )
    enrolled_at: Mapped[datetime] = mapped_column(server_default=func.now())

    course: Mapped[Course] = relationship(back_populates="enrollments")
    student: Mapped[Student] = relationship(back_populates="enrollments")


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("role IN ('student', 'admin')", name="role"),
        CheckConstraint("char_length(bio)<=280 AND char_length(admin_name) BETWEEN 2 AND 120", name="profile"),
        CheckConstraint("avatar IN ('initials','fox','owl','frog','bear','cat','rabbit','custom') AND "
                        "((avatar='custom' AND avatar_data IS NOT NULL AND octet_length(avatar_data) BETWEEN 1 AND 131072)"
                        " OR (avatar<>'custom' AND avatar_data IS NULL))", name="avatar"),
        CheckConstraint("avatar_version >= 0 AND token_version >= 0", name="versions"),
    )

    id: Mapped[int] = mapped_column(
        BigInteger, Identity(always=True), primary_key=True
    )
    email: Mapped[str] = mapped_column(unique=True)
    student: Mapped[Student | None] = relationship()
    password_hash: Mapped[str]
    token_version: Mapped[int] = mapped_column(server_default=text("0"))
    admin_name: Mapped[str] = mapped_column(server_default=text("'Administrator'"))
    bio: Mapped[str] = mapped_column(server_default=text("''"))
    avatar: Mapped[str] = mapped_column(server_default=text("'initials'"))
    avatar_version: Mapped[int] = mapped_column(server_default=text("0"))
    avatar_data: Mapped[bytes | None] = mapped_column(LargeBinary, deferred=True)
    role: Mapped[str] = mapped_column(server_default=text("'student'"))
    student_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("students.id", ondelete="SET NULL"),
        unique=True,
        nullable=True,
    )


class Lesson(Base):
    __tablename__ = "lessons"
    __table_args__ = (
        CheckConstraint("position >= 1", name="position"),
        CheckConstraint("char_length(title) BETWEEN 3 AND 120", name="title"),
        CheckConstraint("char_length(description) <= 2000", name="description"),
        CheckConstraint("duration_seconds BETWEEN 1 AND 21600", name="duration"),
        CheckConstraint("(video_key IS NULL AND video_type IS NULL AND video_size IS NULL) OR "
                        "(video_key IS NOT NULL AND video_type IS NOT NULL AND video_size IS NOT NULL "
                        "AND video_type IN ('mp4','webm') AND video_size > 0)", name="video"),
        Index(None, "course_id", "position", "id"),
    )
    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    course_id: Mapped[str] = mapped_column(ForeignKey("courses.id", ondelete="CASCADE"))
    position: Mapped[int]
    title: Mapped[str]
    description: Mapped[str]
    duration_seconds: Mapped[int]
    is_preview: Mapped[bool] = mapped_column(server_default=text("false"))
    resources: Mapped[list[str]] = mapped_column(ARRAY(Text), server_default=text("'{}'"))
    video_key: Mapped[str | None] = mapped_column(unique=True)
    video_type: Mapped[str | None]
    video_size: Mapped[int | None] = mapped_column(BigInteger)


class StudentLesson:
    student_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("students.id", ondelete="CASCADE"), primary_key=True)
    lesson_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("lessons.id", ondelete="CASCADE"), primary_key=True, index=True)


class LessonProgress(StudentLesson, Base):
    __tablename__ = "lesson_progress"
    completed_at: Mapped[datetime] = mapped_column(server_default=func.now())


class Playback(StudentLesson, Base):
    __tablename__ = "playback"
    __table_args__ = (CheckConstraint("position_seconds BETWEEN 0 AND 21600", name="position"),)
    position_seconds: Mapped[int]
    updated_at: Mapped[datetime] = mapped_column(server_default=func.now())


class Favorite(Base):
    __tablename__ = "favorites"
    student_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("students.id", ondelete="CASCADE"), primary_key=True)
    course_id: Mapped[str] = mapped_column(ForeignKey("courses.id", ondelete="CASCADE"), primary_key=True, index=True)


class CourseEmbedding(Base):
    __tablename__ = "course_embeddings"
    __table_args__ = (CheckConstraint("cardinality(embedding) > 0 AND char_length(content_hash)=64", name="content"),)
    course_id: Mapped[str] = mapped_column(ForeignKey("courses.id", ondelete="CASCADE"), primary_key=True)
    model: Mapped[str]
    content_hash: Mapped[str]
    embedding: Mapped[list[float]] = mapped_column(ARRAY(REAL))
    updated_at: Mapped[datetime] = mapped_column(server_default=func.now())


class Installation(Base):
    __tablename__ = "installation"
    __table_args__ = (CheckConstraint("id=1 AND mode IN ('production','development')", name="mode"),)
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=False)
    mode: Mapped[str]


    tracks_loaded: Mapped[bool] = mapped_column(server_default=text("false"))


class Chat(Base):
    __tablename__ = "chats"
    __table_args__ = (
        CheckConstraint("char_length(title) BETWEEN 1 AND 90", name="title"),
        Index(None, "owner_id", "updated_at"),
    )
    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    lesson_id: Mapped[int | None] = mapped_column(ForeignKey("lessons.id", ondelete="SET NULL"), index=True)
    title: Mapped[str]
    updated_at: Mapped[datetime] = mapped_column(server_default=func.now())
    revision: Mapped[int] = mapped_column(server_default=text("0"))


class ChatMessage(Base):
    __tablename__ = "chat_messages"
    __table_args__ = (
        CheckConstraint("role IN ('user','assistant')", name="role"),
        CheckConstraint("char_length(content) BETWEEN 1 AND 8000", name="content"),
        Index(None, "chat_id", "id"),
    )
    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    chat_id: Mapped[int] = mapped_column(ForeignKey("chats.id", ondelete="CASCADE"))
    role: Mapped[str]
    content: Mapped[str]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


class Certificate(Base):
    __tablename__ = "certificates"
    __table_args__ = (
        UniqueConstraint("student_id", "course_id"),
        CheckConstraint("code ~ '^[a-zA-Z0-9_-]{22}$'", name="code"),
        CheckConstraint("char_length(student_name) BETWEEN 2 AND 120 AND "
                        "char_length(course_title) BETWEEN 3 AND 120", name="snapshot"),
        CheckConstraint("revoked_at IS NULL OR revoked_at>=issued_at", name="revocation"),
        Index(None, "issued_at", "code"),
    )
    code: Mapped[str] = mapped_column(primary_key=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("students.id", ondelete="CASCADE"))
    course_id: Mapped[str | None] = mapped_column(ForeignKey("courses.id", ondelete="SET NULL"), index=True)
    student_name: Mapped[str]
    course_title: Mapped[str]
    issued_at: Mapped[datetime] = mapped_column(server_default=func.now())
    revoked_at: Mapped[datetime | None]
