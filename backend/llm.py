"""Shared OpenAI-compatible JSON generation with bounded retries and fallback."""

import asyncio
import json
import os
from dataclasses import dataclass
from typing import Callable, TypeVar
from urllib.parse import urlsplit

import httpx

T = TypeVar("T")
MAX_RESPONSE_BYTES = 1_000_000
ATTEMPT_SECONDS = 25


class LLMError(Exception):
    def __init__(self, code: str, message: str, status: int = 502):
        super().__init__(message)
        self.code, self.message, self.status = code, message, status


@dataclass(frozen=True)
class Provider:
    base_url: str
    model: str
    key: str


def _provider(prefix: str) -> Provider | None:
    key = os.getenv(prefix + "LLM_API_KEY", "").strip()
    model = os.getenv(prefix + "LLM_MODEL", "").strip()
    if not key or not model or key.startswith("replace_") or model.startswith("replace_"):
        return None
    url = os.getenv(prefix + "LLM_BASE_URL", "https://api.openai.com/v1").strip().rstrip("/")
    try:
        parsed = urlsplit(url)
        _ = parsed.port
    except ValueError as exc:
        raise LLMError("provider_config", "Set a valid LLM_BASE_URL in the backend .env.", 503) from exc
    if (not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment
            or not (parsed.scheme == "https" or
                    (parsed.scheme == "http" and parsed.hostname in {"localhost", "127.0.0.1", "::1"}))):
        raise LLMError("provider_config", "Set a valid LLM_BASE_URL in the backend .env.", 503)
    return Provider(url, model, key)


async def _request(client: httpx.AsyncClient, provider: Provider, messages: list[dict]) -> str:
    async with client.stream(
        "POST", provider.base_url + "/chat/completions",
        headers={"Authorization": "Bearer " + provider.key},
        json={"model": provider.model, "messages": messages, "response_format": {"type": "json_object"}},
    ) as response:
        response.raise_for_status()
        body = bytearray()
        async for chunk in response.aiter_bytes():
            body.extend(chunk)
            if len(body) > MAX_RESPONSE_BYTES:
                raise ValueError("Provider response too large")
    envelope = json.loads(body)
    content = envelope["choices"][0]["message"]["content"]
    if not isinstance(content, str):
        raise ValueError("Missing text content")
    return content


def _parse(content: str):
    content = content.strip()
    if content.startswith("```json\n") and content.endswith("```"):
        content = content[8:-3].strip()
    return json.loads(content)


async def generate_json(messages: list[dict], validate: Callable[[object], T]) -> T:
    """At most two attempts per provider; validation is part of each attempt.

    A configured backup is tried after primary failure. Provider error bodies,
    credentials and raw generated text never become user-facing errors.
    """
    providers = []
    config_error = None
    for prefix in ("", "BACKUP_"):
        try:
            provider = _provider(prefix)
            if provider:
                providers.append(provider)
        except LLMError as exc:
            config_error = exc
    if not providers:
        raise config_error or LLMError(
            "provider_not_configured", "Add LLM_API_KEY and LLM_MODEL to the backend .env, then restart the backend.", 503
        )
    last_error = LLMError("provider_unavailable", "The AI service is unavailable. Please try again.")
    async with httpx.AsyncClient(timeout=httpx.Timeout(20, connect=5), follow_redirects=False) as client:
        for provider in providers:
            attempt_messages = list(messages)
            for _ in range(2):
                try:
                    text = await asyncio.wait_for(_request(client, provider, attempt_messages), ATTEMPT_SECONDS)
                    return validate(_parse(text))
                except (ValueError, TypeError, KeyError, IndexError):
                    last_error = LLMError("invalid_ai_output", "The AI returned incomplete or ungrounded study material. Please try again.")
                    attempt_messages = messages + [{"role": "user", "content": "The previous response failed validation. Return fresh JSON matching the exact requested schema and all original source, field, uniqueness and count constraints."}]
                except (httpx.TimeoutException, asyncio.TimeoutError):
                    last_error = LLMError("provider_timeout", "The AI service timed out. Please try again.", 504)
                except httpx.HTTPStatusError as exc:
                    status = exc.response.status_code
                    if status == 429:
                        last_error = LLMError("provider_rate_limit", "The AI service is busy or its quota is exhausted. Please try again later.", 429)
                        break
                    if status in {400, 401, 403, 404, 422}:
                        last_error = LLMError("provider_config", "Check the backend provider URL, API key, model and JSON-mode support.", 503)
                        break
                    last_error = LLMError("provider_unavailable", "The AI service is unavailable. Please try again.")
                except httpx.RequestError:
                    last_error = LLMError("provider_unavailable", "Cannot reach the AI service. Please try again.")
    raise last_error
