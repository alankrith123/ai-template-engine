"""A tiny Markdown reader for generated text: blocks (paragraphs, headings, lists) and inline runs."""

import re
from dataclasses import dataclass


@dataclass
class Block:
    kind: str  # paragraph | heading | bullet | number
    text: str
    level: int = 0  # heading level


@dataclass
class Run:
    text: str
    bold: bool = False
    italic: bool = False
    citation: bool = False  # text is the reference number


def parse_blocks(markdown: str) -> list[Block]:
    blocks: list[Block] = []
    paragraph: list[str] = []

    def flush() -> None:
        if paragraph:
            blocks.append(Block("paragraph", " ".join(paragraph).strip()))
            paragraph.clear()

    for raw in markdown.splitlines():
        line = raw.strip()
        if not line:
            flush()
            continue
        if m := re.match(r"^(#{1,6})\s+(.*)", line):
            flush()
            blocks.append(Block("heading", m.group(2).strip(), len(m.group(1))))
        elif m := re.match(r"^[-*•]\s+(.*)", line):
            flush()
            blocks.append(Block("bullet", m.group(1).strip()))
        elif m := re.match(r"^\d+[.)]\s+(.*)", line):
            flush()
            blocks.append(Block("number", m.group(1).strip()))
        else:
            paragraph.append(line)
    flush()
    return blocks


_INLINE = re.compile(r"(\*\*[^*]+\*\*|\*[^*]+\*|_[^_]+_|\[\^\d+\])")


def parse_inline(text: str) -> list[Run]:
    runs: list[Run] = []
    for part in _INLINE.split(text):
        if not part:
            continue
        if part.startswith("[^"):
            runs.append(Run(part[2:-1], citation=True))
        elif part.startswith("**") and part.endswith("**") and len(part) > 4:
            runs.append(Run(part[2:-2], bold=True))
        elif (part.startswith("*") and part.endswith("*")) or (part.startswith("_") and part.endswith("_")):
            runs.append(Run(part[1:-1], italic=True))
        else:
            runs.append(Run(part))
    for i, run in enumerate(runs):
        if run.citation and i and not runs[i - 1].citation:
            runs[i - 1].text = runs[i - 1].text.rstrip()
    return [r for r in runs if r.text]


def plain_text(text: str, keep_citations: bool = True) -> str:
    """Strip Markdown emphasis; citations become [n] (or vanish)."""
    out = []
    for run in parse_inline(text):
        if run.citation:
            if keep_citations:
                out.append(f" [{run.text}]")
        else:
            out.append(run.text)
    return re.sub(r"\s+", " ", "".join(out)).strip()


def sentences(text: str) -> list[str]:
    """Split into sentences, keeping citation markers with the sentence they follow."""
    parts = re.split(r"(?<=[.!?])((?:\s*\[\^\d+\])*)\s+(?=[A-Z0-9\"'(])", text)
    out, i = [], 0
    while i < len(parts):
        sentence = parts[i] + (parts[i + 1] if i + 1 < len(parts) else "")
        if sentence.strip():
            out.append(sentence.strip())
        i += 2
    return out
