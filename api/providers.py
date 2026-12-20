"""Provider boundary. No redirects, retries, fallback models or environment proxies."""
import asyncio
import json
from pathlib import Path

import httpx
from config import settings as cfg
from privacy import checked
from services import ServiceError

PROMPT = Path(__file__).with_name("prompts").joinpath("tutor.md").read_text(encoding="utf8")
QUOTA = "Provider limit reached. Try later or ask the administrator to select local Ollama."
DOWN = "Tutor provider unavailable. Check the server configuration or try again later."
INVALID = "Incomplete provider response. No messages were saved."


class ProviderError(Exception):
    pass


def ready(provider):
    if provider not in {"mock", cfg.tutor_provider}:
        raise ServiceError("forbidden")
    if provider == "openrouter" and not cfg.openrouter_api_key.strip():
        raise ServiceError("ai-unavailable", "OpenRouter Free requires a key in the API environment.")
    if provider == "openai" and not (cfg.tutor_allow_paid and cfg.openai_api_key.strip()):
        raise ServiceError("ai-unavailable", "Paid Tutor access is disabled or not configured.")


def messages(history, question, language, records):
    """Only the whitelisted learning fields and bounded messages cross this boundary."""
    context = json.dumps(records, ensure_ascii=False)
    prompt = PROMPT + "\nLanguage: " + language + "\nReference data: " + checked(context)
    return [{"role": "system", "content": prompt},
            *[{"role": m.role, "content": checked(m.content)} for m in history],
            {"role": "user", "content": checked(question)}]


async def remote(provider, turns):
    router = provider == "openrouter"
    if router:
        url = "https://openrouter.ai/api/v1/chat/completions"
        headers = {"Authorization": "Bearer " + cfg.openrouter_api_key}
        body = dict(model=cfg.openrouter_model, messages=turns, stream=True, max_tokens=1000)
    elif provider == "ollama":
        url = cfg.ollama_base_url + "/api/chat"
        headers = {}
        body = dict(model=cfg.ollama_model, messages=turns, stream=True, options={"num_predict": 1000})
    else:
        raise ProviderError(DOWN)
    async with httpx.AsyncClient(timeout=18, trust_env=False, follow_redirects=False) as client:
        async with client.stream("POST", url, json=body, headers=headers) as res:
            if res.status_code in {402, 429}:
                raise ProviderError(QUOTA)
            if res.status_code != 200:
                raise ProviderError(DOWN)
            async for line in res.aiter_lines():
                if not line or line.startswith(":"):
                    continue
                if len(line) > 64000:
                    raise ProviderError(INVALID)
                if router:
                    if not line.startswith("data:"):
                        continue
                    line = line[5:].strip()
                    if line == "[DONE]":
                        return
                obj = json.loads(line)
                if obj.get("error"):
                    raise ProviderError(DOWN)
                if router:
                    if not obj.get("choices"):
                        continue
                    choice = obj["choices"][0]
                    if choice.get("finish_reason") not in (None, "stop"):
                        raise ProviderError(INVALID)
                    part = choice["delta"].get("content")
                else:
                    part = obj.get("message", {}).get("content")
                if part:
                    yield part
                if not router and obj.get("done") is True:
                    if obj.get("done_reason") == "length":
                        raise ProviderError(INVALID)
                    return
    raise ProviderError(INVALID)


async def chunks(provider, turns, mock):
    ready(provider)
    if provider == "mock":
        for offset in range(0, len(mock), 16):
            await asyncio.sleep(0.025)
            yield mock[offset:offset+16]
    elif provider == "openai":
        from openai import AsyncOpenAI
        async with AsyncOpenAI(api_key=cfg.openai_api_key, base_url="https://api.openai.com/v1",
                               max_retries=0, timeout=18) as client:
            async with client.chat.completions.stream(
                    model=cfg.openai_model, messages=turns, max_completion_tokens=1000, store=False) as stream:
                async for event in stream:
                    if event.type == "content.delta":
                        yield event.delta
                result = await stream.get_final_completion()
                if result.choices[0].finish_reason != "stop":
                    raise ProviderError(INVALID)
    else:
        async for part in remote(provider, turns):
            yield part
