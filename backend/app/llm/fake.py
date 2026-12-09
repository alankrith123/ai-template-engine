"""A scripted provider for tests and offline demos (LLM_PROVIDER=fake)."""

import asyncio
import json
import re
from collections.abc import AsyncIterator

from app.llm.base import LLMError, LLMStatus


class FakeProvider:
    """Without a script, writes a short cited paragraph or returns the outline it was given."""

    name = "fake"
    model = "fake"

    def __init__(self) -> None:
        self.replies: list[str] = []  # tests push replies here; used first-in, first-out
        self.prompts: list[str] = []
        self.error: str | None = None  # set to make every call fail with this message

    def _reply(self, prompt: str, json_mode: bool) -> str:
        self.prompts.append(prompt)
        if self.error:
            raise LLMError(self.error)
        if self.replies:
            return self.replies.pop(0)
        if json_mode:
            match = re.search(r"CURRENT OUTLINE:\s*(\[.*?\])\s*\n\n", prompt, re.S)
            sections = json.loads(match.group(1)) if match else []
            return json.dumps({"message": "No changes (offline demo model).", "sections": sections})
        sources = sorted(set(re.findall(r"^\[(\d+)\]", prompt, re.M)), key=int)[:2] or ["1"]
        cites = "".join(f"[{n}]" for n in sources)
        return f"This section summarises what the uploaded sources say about the topic {cites}. It is written by the offline demo model."

    async def complete(self, prompt, *, system="", temperature=0.4, max_tokens=1024, json_mode=False) -> str:
        return self._reply(prompt, json_mode)

    async def stream(self, prompt, *, system="", temperature=0.4, max_tokens=1024) -> AsyncIterator[str]:
        text = self._reply(prompt, False)
        for word in re.findall(r"\S+\s*", text):
            await asyncio.sleep(0)
            yield word

    async def status(self) -> LLMStatus:
        return LLMStatus(self.name, self.model, True, "Offline demo model")
