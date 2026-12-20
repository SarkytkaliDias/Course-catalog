"""Explicit Compose bootstrap. The running application has no baked-in fallback."""
from pathlib import Path
import os
import secrets
from urllib.parse import quote


def resolve(name, directory, minimum):
    value = os.environ.get(name, "")
    path = Path(directory) / "value"
    if value == "generate-local" and os.environ.get("ENV") == "development":
        value = path.read_text() if path.exists() else secrets.token_urlsafe(48)
    if value == "generate-local" or len(value.strip()) < minimum:
        raise SystemExit("Missing, weak or disallowed value for " + name)
    if path.exists() and path.read_text() != value:
        raise SystemExit("Secret volume mismatch for " + name + ". Follow the rotation procedure.")
    if not path.exists():
        with path.open("x") as f:
            f.write(value)
        path.chmod(0o444 if name == "POSTGRES_PASSWORD" else 0o400)
    return value


def inject():
    if os.environ.get("ENV") != "development":
        return
    if os.environ.get("SECRET_KEY") == "generate-local":
        os.environ["SECRET_KEY"] = Path("/run/signing/value").read_text()
    if os.environ.get("DATABASE_URL") == "generate-local":
        password = quote(Path("/run/database/value").read_text(), safe="")
        os.environ["DATABASE_URL"] = "postgresql+psycopg://nexus:" + password + "@db:5432/nexus"


if __name__ == "__main__":
    resolve("SECRET_KEY", "/run/signing", 32)
    resolve("POSTGRES_PASSWORD", "/run/database", 20)
    url = os.environ.get("DATABASE_URL", "")
    if not url or (url == "generate-local" and os.environ.get("ENV") != "development"):
        raise SystemExit("Set DATABASE_URL")
