"""Prompts for writing a section from retrieved sources, and turning [n] markers into citations."""

import re

from app.core.retrieval import RetrievedChunk
from app.models import Project, Section

WORD_TARGETS = {"short": 120, "medium": 250, "long": 450}

WRITER_SYSTEM = """You write sections of professional documents using ONLY the numbered sources you are given.
Rules:
- Every sentence that states a fact from a source ends with its citation in square brackets, like [1] or [2][3].
- Use only source numbers that appear in the list. Never invent sources, numbers, quotes or facts.
- If the sources don't cover something, leave it out rather than guessing.
- Write flowing paragraphs in Markdown. Use **bold** sparingly and bullet lists only when they help.
- Do not repeat the section title as a heading, and do not add a references list."""


def build_section_prompt(project: Project, section: Section, sources: list[RetrievedChunk]) -> str:
    target = WORD_TARGETS.get(section.length, 250)
    others = [s.title for s in project.sections if s.id != section.id]
    numbered = "\n\n".join(
        f"[{i}] {src.filename}{f', {src.location}' if src.location else ''}\n{src.text.strip()}" for i, src in enumerate(sources, 1)
    )
    lines = [
        f"DOCUMENT: {project.name}",
        f"DOCUMENT DESCRIPTION: {project.description}" if project.description else "",
        f"OTHER SECTIONS (don't cover their topics): {', '.join(others)}" if others else "",
        "",
        f"SECTION TO WRITE: {section.title}",
        f"Focus: {section.focus or section.title}",
        f"Tone: {section.tone or project.tone}",
        f"Length: about {target} words",
        "",
        "SOURCES:",
        numbered,
        "",
        f"Write the '{section.title}' section now, citing sources as [n].",
    ]
    return "\n".join(line for line in lines if line is not None)


_MARKER = re.compile(r"\[\^?(\d+(?:\s*,\s*\d+)*)\]")


def resolve_citations(text: str, sources: list[RetrievedChunk]) -> tuple[str, list[dict]]:
    """Rewrite [n] / [^n] / [1, 2] markers as section-local [^k] footnotes, numbered by first use.

    Markers pointing at sources that don't exist are removed. Returns (text, citations).
    """
    mapping: dict[int, int] = {}
    citations: list[dict] = []

    def replace(match: re.Match) -> str:
        out = []
        for raw in re.split(r"\s*,\s*", match.group(1)):
            n = int(raw)
            if not 1 <= n <= len(sources):
                continue
            if n not in mapping:
                src = sources[n - 1]
                mapping[n] = len(citations) + 1
                citations.append(
                    {
                        "number": mapping[n],
                        "document_id": src.document_id,
                        "filename": src.filename,
                        "location": src.location,
                        "snippet": _snippet(src.text),
                        "chunk_id": src.chunk_id,
                        "score": src.score,
                    }
                )
            out.append(f"[^{mapping[n]}]")
        return "".join(dict.fromkeys(out))  # drop repeats like [1][1]

    resolved = _MARKER.sub(replace, text)
    resolved = re.sub(r"(\[\^\d+\])(?:\s*\1)+", r"\1", resolved)  # [^2][^2] -> [^2]
    resolved = re.sub(r"[ \t]+(?=\[\^)", " ", resolved)  # tidy spaces before markers
    resolved = re.sub(r"[ \t]+([.,;:!?])", r"\1", resolved)  # left behind by removed markers
    return resolved.strip(), citations


def strip_title_heading(text: str, title: str) -> str:
    """Models sometimes start with the section title as a heading; drop it."""
    lines = text.lstrip().splitlines()
    if lines and re.sub(r"^[#*\s]+|[*\s:]+$", "", lines[0]).lower() == title.lower():
        lines = lines[1:]
    return "\n".join(lines).strip()


def _snippet(text: str, limit: int = 320) -> str:
    text = " ".join(text.split())
    return text if len(text) <= limit else text[: limit - 1].rsplit(" ", 1)[0] + "…"
