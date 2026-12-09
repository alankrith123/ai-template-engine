"""Ollama (local models) via its HTTP API."""

import json
from collections.abc import AsyncIterator

import httpx

from app.llm.base import LLMError, LLMStatus


class OllamaProvider:
    name = "ollama"

    def __init__(self, base_url: str, model: str, timeout: float):
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout = httpx.Timeout(timeout, connect=5.0)

    def _payload(self, prompt: str, system: str, temperature: float, max_tokens: int, stream: bool) -> dict:
        messages = ([{"role": "system", "content": system}] if system else []) + [{"role": "user", "content": prompt}]
        return {
            "model": self.model,
            "messages": messages,
            "stream": stream,
            "options": {"temperature": temperature, "num_predict": max_tokens},
        }

    async def complete(self, prompt, *, system="", temperature=0.4, max_tokens=1024, json_mode=False) -> str:
        payload = self._payload(prompt, system, temperature, max_tokens, stream=False)
        if json_mode:
            payload["format"] = "json"
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                r = await client.post(f"{self.base_url}/api/chat", json=payload)
        except httpx.HTTPError as exc:
            raise LLMError(self._connect_hint(exc)) from exc
        if r.status_code != 200:
            raise LLMError(self._error_text(r.status_code, r.text))
        return r.json().get("message", {}).get("content", "")

    async def stream(self, prompt, *, system="", temperature=0.4, max_tokens=1024) -> AsyncIterator[str]:
        payload = self._payload(prompt, system, temperature, max_tokens, stream=True)
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                async with client.stream("POST", f"{self.base_url}/api/chat", json=payload) as r:
                    if r.status_code != 200:
                        raise LLMError(self._error_text(r.status_code, (await r.aread()).decode(errors="replace")))
                    async for line in r.aiter_lines():
                        if not line.strip():
                            continue
                        data = json.loads(line)
                        if data.get("error"):
                            raise LLMError(f"Ollama: {data['error']}")
                        piece = data.get("message", {}).get("content", "")
                        if piece:
                            yield piece
                        if data.get("done"):
                            return
        except httpx.HTTPError as exc:
            raise LLMError(self._connect_hint(exc)) from exc

    async def status(self) -> LLMStatus:
        try:
            async with httpx.AsyncClient(timeout=httpx.Timeout(5.0)) as client:
                r = await client.get(f"{self.base_url}/api/tags")
            names = [m.get("name", "") for m in r.json().get("models", [])]
        except (httpx.HTTPError, ValueError):
            return LLMStatus(self.name, self.model, False, f"Ollama isn't running at {self.base_url}")
        wanted = self.model.split(":")[0]
        if any(n.split(":")[0] == wanted for n in names):
            return LLMStatus(self.name, self.model, True, "Connected")
        return LLMStatus(self.name, self.model, False, f"Model '{self.model}' isn't installed. Run: ollama pull {self.model}")

    def _connect_hint(self, exc: Exception) -> str:
        if isinstance(exc, httpx.TimeoutException):
            return "The local model took too long to answer. Try a smaller model or a shorter section."
        return f"Can't reach Ollama at {self.base_url}. Start it with 'ollama serve'."

    def _error_text(self, status: int, body: str) -> str:
        try:
            message = json.loads(body).get("error", body)
        except ValueError:
            message = body
        if status == 404 and "not found" in str(message).lower():
            return f"Model '{self.model}' isn't installed. Run: ollama pull {self.model}"
        return f"Ollama error {status}: {str(message)[:300]}"
