from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit
from pydantic import Field, ValidationError, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from init_keys import inject


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", hide_input_in_errors=True)
    database_url: str = Field(min_length=1)
    secret_key: str = Field(min_length=32)
    access_token_minutes: int = Field(default=15, ge=1, le=1440)
    env: Literal["development", "production"] = "development"
    frontend_origin: str
    graphql_introspection: bool = True
    admin_email: str = ""
    admin_password: str = ""
    ai_mode: Literal["mock", "live"] = "mock"
    tutor_provider: Literal["mock", "openrouter", "ollama", "openai"] = "mock"
    openrouter_api_key: str = ""
    openrouter_model: Literal["openrouter/free"] = "openrouter/free"
    ollama_base_url: str = "http://host.docker.internal:11434"
    ollama_model: str = Field(default="qwen3:4b", pattern=r"^[a-zA-Z0-9_.:/-]{1,96}$")
    tutor_allow_paid: bool = False
    openai_api_key: str = ""
    openai_model: str = "gpt-4.1-mini"
    openai_embedding_model: str = "text-embedding-3-small"
    embedding_dimensions: int = Field(default=512, ge=8, le=3072)
    search_min_score: float = Field(default=0.12, ge=0, le=1)
    video_dir: Path = Path("/data/videos")
    max_video_mb: int = Field(default=50, ge=1)

    @field_validator("ollama_base_url")
    @classmethod
    def local_ollama(cls, value):
        u = urlsplit(value)
        if (u.scheme not in {"http", "https"} or u.hostname not in
                {"127.0.0.1", "localhost", "::1", "host.docker.internal", "ollama"} or
                u.username is not None or u.password is not None or u.path not in ("", "/")
                or u.query or u.fragment or u.port == 0):
            raise ValueError("Use a local Ollama instance")
        return value.rstrip("/")

    @field_validator("ollama_model")
    @classmethod
    def local_model(cls, value):
        if "cloud" in value.lower() or "/" in value or ".." in value:
            raise ValueError("Use a locally installed model")
        return value

    @field_validator("secret_key")
    @classmethod
    def key_strength(cls, value):
        if len(value.strip()) < 32:
            raise ValueError("Use at least 32 nonblank characters")
        return value

    @field_validator("frontend_origin")
    @classmethod
    def origin(cls, v):
        url = urlsplit(v)
        if url.scheme not in {"http", "https"} or not url.hostname or "*" in v or url.username or url.path or url.query or url.fragment:
            raise ValueError("Expected a single exact origin")
        return v

    @property
    def production(self):
        return self.env == "production"


try:
    inject()
    settings = Settings()
except ValidationError as exc:
    raise SystemExit("Invalid or missing settings: " + ", ".join(str(e["loc"][0]).upper() for e in exc.errors())) from None
if settings.production and not settings.frontend_origin.startswith("https://"):
    raise SystemExit("FRONTEND_ORIGIN must use HTTPS in production")
