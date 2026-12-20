from datetime import datetime
from typing import Annotated, Literal
from email_validator import validate_email, EmailNotValidError
from pydantic import BaseModel, ConfigDict, Field, StrictBool, field_validator
from pydantic.alias_generators import to_camel

Level = Literal["beginner", "intermediate", "advanced"]
Slug = Annotated[str, Field(pattern=r"^[a-z0-9]+(-[a-z0-9]+)*$", max_length=64)]
Title = Annotated[str, Field(min_length=3, max_length=120)]
Description = Annotated[str, Field(max_length=2000)]
Positive = Annotated[int, Field(strict=True, ge=1, le=2147483647)]


class CamelModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, validate_by_name=True,
                              validate_by_alias=True, from_attributes=True, extra="forbid")


class StudentIn(CamelModel):
    name: str = Field(min_length=2, max_length=120)
    email: str = Field(max_length=254)

    @field_validator("email")
    @classmethod
    def valid_email(cls, v):
        try:
            return validate_email(v.strip(), check_deliverability=False, test_environment=True).normalized.lower()
        except EmailNotValidError:
            raise ValueError("Enter a valid email address") from None

    @field_validator("name")
    @classmethod
    def valid_name(cls, v):
        if len(v.strip()) < 2:
            raise ValueError("Enter at least two characters")
        return v.strip()


class Register(StudentIn):
    password: str = Field(min_length=15, max_length=128)


class StudentOut(StudentIn):
    id: int


class UserOut(CamelModel):
    avatar: str
    avatar_version: int
    id: int
    email: str
    role: str
    student_id: int | None


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int


class CourseEdit(CamelModel):
    title: Title
    description: Description = ""
    credits: Positive
    is_elective: StrictBool = False
    level: Level

    @field_validator("title")
    @classmethod
    def valid_title(cls, v):
        if len(v.strip()) < 3:
            raise ValueError("Enter at least three characters")
        return v.strip()


class CourseIn(CourseEdit):
    id: Slug


class CourseOut(CourseIn):
    likes: int
    lessons_count: int
    duration_seconds: int
    enrolled_count: int


class CourseStats(CamelModel):
    course_id: str
    enrolled: int


class EnrollmentIn(CamelModel):
    course_id: Slug
    student_id: Positive


class EnrollmentOut(EnrollmentIn):
    id: int
    enrolled_at: datetime


class EnrollmentDetail(EnrollmentOut):
    course_title: str
    student_name: str


class LessonIn(CamelModel):
    resources: list[Annotated[str, Field(max_length=512)]] | None = Field(default=None, max_length=5)

    @field_validator("resources")
    @classmethod
    def safe_links(cls, links):
        from urllib.parse import urlsplit, parse_qs
        hosts = {"youtube.com", "www.youtube.com", "youtu.be", "vimeo.com", "www.vimeo.com",
                 "docs.krita.org", "ai.google.dev", "docs.godotengine.org", "developer.mozilla.org",
                 "developers.google.com", "www.cisa.gov", "www.blackmagicdesign.com", "www.khanacademy.org",
                 "ocw.mit.edu", "www.coursera.org", "docs.python.org"}
        for link in links or []:
            url = urlsplit(link)
            if (not link.isascii() or any(ord(ch) <= 32 or ord(ch) == 127 for ch in link)
                    or "\\" in link or url.scheme != "https" or url.netloc not in hosts
                    or not url.path.strip("/") or url.path.startswith("//")
                    or url.path.lower().startswith(("/redirect", "/attribution_link"))
                    or set(parse_qs(url.query, keep_blank_values=True)) - {"v", "t", "list", "index", "start"}):
                raise ValueError("Use an approved HTTPS learning link without tracking parameters")
        if links and len(set(links)) != len(links):
            raise ValueError("Duplicate resource")
        return links

    title: Title
    description: Description = ""
    duration_seconds: int = Field(strict=True, ge=1, le=21600)
    is_preview: StrictBool = False
    position: Positive | None = None

    @field_validator("title")
    @classmethod
    def valid_title(cls, v):
        return CourseEdit.valid_title(v)


class LessonPublic(CamelModel):
    id: int
    title: str
    duration_seconds: int
    position: int
    is_preview: bool


class LessonAdmin(LessonPublic):
    has_video: bool
    video_type: str | None
    video_size: int | None


class LessonDetail(LessonAdmin):
    resources: list[str]
    description: str
    course_id: str


class Completion(CamelModel):
    completed: StrictBool


class Position(CamelModel):
    position_seconds: int = Field(strict=True, ge=0, le=21600)


class Progress(CamelModel):
    completed_lesson_ids: list[int] = []
    completed_lessons: int = 0
    total_lessons: int = 0
    percent: int = 0
    next_lesson_id: int | None = None
    resume_lesson_id: int | None = None
    position_seconds: int = 0


class Ticket(CamelModel):
    ticket: str


class Health(CamelModel):
    status: Literal["ok"]


class Interest(CamelModel):
    interests: str = Field(min_length=3, max_length=500, pattern=r"\S")


class Question(CamelModel):
    question: str = Field(min_length=3, max_length=500, pattern=r"\S")


class Hit(CamelModel):
    course_id: str
    title: str
    score: float


class Suggestion(CamelModel):
    course_id: str
    reason: str = Field(min_length=1, max_length=300, pattern=r"\S")


class Suggestions(CamelModel):
    recommendations: list[Suggestion] = Field(min_length=1, max_length=5)


class Recommendations(Suggestions):
    mode: str
    model: str


class Answer(CamelModel):
    answer: str
    sources: list[Hit]
