"""Google Gemini via the Generative Language REST API (no SDK needed)."""

import json
from collections.abc import AsyncIterator

import httpx

from app.llm.base import LLMError, LLMStatus

API = "https://generativelanguage.googleapis.com/v1beta"


class GeminiProvider:
    name = "gemini"

    def __init__(self, api_key: str, model: str, timeout: float):
        self.api_key = api_key
        self.model = model
        self.timeout = httpx.Timeout(timeout, connect=10.0)

    @property
    def _headers(self) -> dict:
        return {"x-goog-api-key": self.api_key, "Content-Type": "application/json"}

    def _payload(self, prompt: str, system: str, temperature: float, max_tokens: int, json_mode: bool = False) -> dict:
        config: dict = {"temperature": temperature, "maxOutputTokens": max_tokens}
        if json_mode:
            config["responseMimeType"] = "application/json"
        payload: dict = {"contents": [{"role": "user", "parts": [{"text": prompt}]}], "generationConfig": config}
        if system:
            payload["systemInstruction"] = {"parts": [{"text": system}]}
        return payload

    @staticmethod
    def _text(data: dict) -> str:
        candidates = data.get("candidates") or []
        if not candidates:
            reason = (data.get("promptFeedback") or {}).get("blockReason")
            if reason:
                raise LLMError(f"Gemini blocked the request ({reason}).")
            return ""
        parts = (candidates[0].get("content") or {}).get("parts") or []
        return "".join(p.get("text", "") for p in parts)

    async def complete(self, prompt, *, system="", temperature=0.4, max_tokens=1024, json_mode=False) -> str:
        url = f"{API}/models/{self.model}:generateContent"
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                r = await client.post(url, headers=self._headers, json=self._payload(prompt, system, temperature, max_tokens, json_mode))
        except httpx.HTTPError as exc:
            raise LLMError(f"Can't reach Gemini: {exc.__class__.__name__}") from exc
        if r.status_code != 200:
            raise LLMError(self._error_text(r))
        return self._text(r.json())

    async def stream(self, prompt, *, system="", temperature=0.4, max_tokens=1024) -> AsyncIterator[str]:
        url = f"{API}/models/{self.model}:streamGenerateContent?alt=sse"
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                async with client.stream("POST", url, headers=self._headers, json=self._payload(prompt, system, temperature, max_tokens)) as r:
                    if r.status_code != 200:
                        await r.aread()
                        raise LLMError(self._error_text(r))
                    async for line in r.aiter_lines():
                        if line.startswith("data:"):
                            piece = self._text(json.loads(line[5:].strip()))
                            if piece:
                                yield piece
        except httpx.HTTPError as exc:
            raise LLMError(f"Can't reach Gemini: {exc.__class__.__name__}") from exc

    async def status(self) -> LLMStatus:
        if not self.api_key:
            return LLMStatus(self.name, self.model, False, "GEMINI_API_KEY is not set")
        try:
            async with httpx.AsyncClient(timeout=httpx.Timeout(8.0)) as client:
                r = await client.get(f"{API}/models/{self.model}", headers=self._headers)
        except httpx.HTTPError:
            return LLMStatus(self.name, self.model, False, "Can't reach Gemini")
        if r.status_code == 200:
            return LLMStatus(self.name, self.model, True, "Connected")
        return LLMStatus(self.name, self.model, False, self._error_text(r))

    def _error_text(self, r: httpx.Response) -> str:
        try:
            message = r.json().get("error", {}).get("message", r.text)
        except ValueError:
            message = r.text
        if r.status_code in (401, 403):
            return "Gemini rejected the API key. Check GEMINI_API_KEY."
        if r.status_code == 429:
            return "Gemini rate limit reached. Wait a minute and try again."
        return f"Gemini error {r.status_code}: {str(message)[:300]}"
