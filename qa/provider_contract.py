"""Run with the API dependencies. No inference, network or live credentials."""
import asyncio
import json
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import patch

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "api"))


async def main():
    from config import settings as cfg, Settings
    from pydantic import ValidationError
    from providers import chunks, messages, ProviderError, QUOTA, ready
    from services import ServiceError

    for option in (dict(openrouter_model="other"), dict(ollama_model="qwen:cloud"),
                   dict(ollama_base_url="https://third-party.invalid")):
        try:
            Settings(**option)
        except ValidationError:
            continue
        raise AssertionError("Unapproved provider configuration accepted")
    print("ok server rejects model substitution, cloud Ollama model and non-local base")
    for secret in ("contact@example.test", "password: test-only", "Bearer example-value",
                   "api_key=test", "+7 111 111 11 11", "меня зовут Тест"):
        try:
            messages([SimpleNamespace(content=secret, role="user")], "Hi", "auto", {})
        except ServiceError as e:
            assert e.code == "invalid-data" and secret not in str(e)
            continue
        raise AssertionError("Unredacted private input")
    print("ok credentials, contact details and identifiers rejected in prior turns")
    calls = []
    fixture = [200, 'data: {"choices":[{"delta":{"content":"Hello"}}]}\n\ndata: [DONE]\n\n']

    def handle(request):
        calls.append(request)
        return httpx.Response(fixture[0], text=fixture[1])

    original = httpx.AsyncClient

    def offline(**kwargs):
        assert not kwargs["trust_env"] and not kwargs["follow_redirects"]
        return original(transport=httpx.MockTransport(handle), **kwargs)

    turns = messages([], "Teach me", "kk", {"courses": []})
    with patch("providers.httpx.AsyncClient", side_effect=offline):
        with patch.object(cfg, "tutor_provider", "openrouter"), patch.object(cfg, "openrouter_api_key", ""):
            try:
                ready("openrouter")
            except ServiceError as e:
                assert e.code == "ai-unavailable" and not calls
            else:
                raise AssertionError("Missing key accepted")
            with patch.object(cfg, "openrouter_api_key", "test-only"):
                assert [s async for s in chunks("openrouter", turns, "")] == ["Hello"]
                for status in [429, 402, 503, 200]:
                    fixture[:] = [status, 'data: {"choices":[{"delta":{"content":"cut"}}]}\n']
                    try:
                        async for _ in chunks("openrouter", turns, ""):
                            pass
                    except ProviderError as exc:
                        assert (str(exc) == QUOTA) == (status in {429, 402})
                    else:
                        raise AssertionError("Upstream failure accepted")
                assert len(calls) == 5
                for req in calls:
                    assert str(req.url) == "https://openrouter.ai/api/v1/chat/completions"
                    body = json.loads(req.content)
                    assert body == {"model": "openrouter/free", "messages": turns, "stream": True, "max_tokens": 1000}
        print("ok simulated Free stream, missing key, 429, 402, 503 and incomplete stream. One request per configured attempt")
        with patch.object(cfg, "tutor_provider", "ollama"):
            fixture[:] = [200, '{"message":{"content":"Hi"},"done":false}\n{"done":true}\n']
            assert [s async for s in chunks("ollama", turns, "")] == ["Hi"]
            assert calls[-1].url.path == "/api/chat" and "authorization" not in calls[-1].headers
        print("ok simulated Ollama NDJSON stream without credentials")
        with patch.object(cfg, "tutor_provider", "openai"), patch.object(cfg, "tutor_allow_paid", False):
            try:
                ready("openai")
            except ServiceError as exc:
                assert exc.code == "ai-unavailable" and len(calls) == 6
            else:
                raise AssertionError("Paid model enabled")
        print("ok paid Tutor disabled, no paid requests")


if __name__ == "__main__":
    asyncio.run(main())
