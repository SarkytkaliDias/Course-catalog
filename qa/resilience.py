"""Supplementary tests. Run with the API environment in an isolated, migrated production-test database."""
import asyncio
import os
from pathlib import Path
import sys
from unittest.mock import patch

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "api"))


async def main():
    if os.getenv("ENV") != "production" or not os.getenv("DATABASE_URL", "").split("?")[0].endswith("/nexus_qa_prod"):
        raise SystemExit("Use a disposable production-mode database named nexus_qa_prod.")
    import ai
    import bootstrap
    from config import settings
    from db import SessionLocal
    from main import app
    from models import User
    from sqlalchemy import select
    from services import ServiceError

    assert not settings.openai_api_key and settings.ai_mode == "live"
    bootstrap.bootstrap()
    bootstrap.bootstrap()
    with SessionLocal() as db:
        users = db.scalars(select(User)).all()
        assert len(users) == 1 and users[0].email == settings.admin_email and users[0].role == "admin"
    print("ok production bootstrap twice, only first administrator")
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="https://local.invalid") as c:
        for url in ("/docs", "/redoc", "/openapi.json"):
            assert (await c.get(url)).status_code == 404
        assert (await c.post("/graphql", json={"query":"{__schema{queryType{name}}}"})).json().get("errors")
        print("ok docs and GraphQL introspection disabled")
        assert (await c.post("/auth/login", data={"username":"admin@example.com","password":bootstrap.ADMIN})).status_code == 401
        token = (await c.post("/auth/login", data={"username":settings.admin_email, "password":settings.admin_password})).json()["access_token"]
        c.headers["Authorization"] = "Bearer " + token
        for url, body in [("/search?q=react",None), ("/ai/ask",{"question":"React"}), ("/ai/recommend",{"interests":"React"})]:
            r = await c.request("GET" if body is None else "POST", url, json=body)
            assert r.status_code == 503 and r.json()["type"].endswith("/ai-unavailable")
        print("ok demo refusal, real admin login, all three live routes without key return 503")
        course = {"id":"fault-check","title":"Fault recovery","credits":2,"level":"advanced"}
        assert (await c.post("/courses", json=course)).status_code == 201
        assert (await c.get("/courses/fault-check")).status_code == 200
        r = await c.post("/courses/fault-check/lessons",json={"title":"Fault check","durationSeconds":8})
        lid = r.json()["id"]
        url = f"/lessons/{lid}/video"
        with patch("media.commit", side_effect=RuntimeError("internal test")):
            r = await c.put(url,content=b"0000ftyp"+bytes(128))
            assert r.status_code == 500 and "internal test" not in r.text
        assert not any(settings.video_dir.iterdir())
        async def interrupted():
            yield b"0000ftyp"
            raise ConnectionError("client disappeared")
        r = await c.put(url,content=interrupted())
        assert r.status_code >= 400 and not any(settings.video_dir.iterdir())
        print("ok failed embedding does not cancel course, failed commit and interrupted stream leave no video files")
        assert (await c.put(url,content=b"0000ftyp"+bytes(128))).status_code == 200
        key, = settings.video_dir.iterdir()
        key.unlink()
        r = await c.get(url)
        assert r.status_code == 404 and r.json()["type"].endswith("/video-not-found") and key.name not in r.text
        assert (await c.delete("/courses/fault-check")).status_code == 204
        print("ok missing physical video is a safe 404")
        with patch.object(ai,"call",return_value=type("Invalid",(),{"output_text":"{}"})()) as provider:
            try:
                ai.generate("recommend","test",[],lambda: {},lambda s: ai.Suggestions.model_validate_json(s))
            except ServiceError as exc:
                assert exc.code=="ai-bad-response" and provider.call_count==2
            else:
                raise AssertionError("Invalid data accepted")
        print("ok 2 malformed provider replies produce ai-bad-response")


if __name__ == "__main__":
    asyncio.run(main())
