"""Split long text into overlapping chunks that fit an LLM prompt."""

import re

_SENTENCE_END = re.compile(r"(?<=[.!?])\s+")


def split_text(text: str, max_chars: int = 1200, overlap: int = 200) -> list[str]:
    """Split on paragraph and sentence boundaries; carry `overlap` characters into the next chunk."""
    text = re.sub(r"[ \t]+", " ", text).strip()
    if len(text) <= max_chars:
        return [text] if text else []

    pieces: list[str] = []
    for paragraph in re.split(r"\n\s*\n", text):
        paragraph = paragraph.strip()
        if not paragraph:
            continue
        if len(paragraph) <= max_chars:
            pieces.append(paragraph)
            continue
        for sentence in _SENTENCE_END.split(paragraph):
            # A single sentence longer than the limit is cut hard.
            while len(sentence) > max_chars:
                pieces.append(sentence[:max_chars])
                sentence = sentence[max_chars:]
            if sentence:
                pieces.append(sentence)

    chunks: list[str] = []
    current = ""
    for piece in pieces:
        candidate = f"{current}\n{piece}" if current else piece
        if len(candidate) <= max_chars:
            current = candidate
            continue
        chunks.append(current)
        tail = current[-overlap:] if overlap else ""
        # Start the overlap at a word boundary.
        tail = tail[tail.find(" ") + 1 :] if " " in tail else tail
        current = f"{tail}\n{piece}" if tail and len(tail) + len(piece) + 1 <= max_chars else piece
    if current:
        chunks.append(current)
    return chunks
