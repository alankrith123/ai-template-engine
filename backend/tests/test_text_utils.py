"""Unit tests for the pure text helpers: chunking, citations, markdown and document assembly."""

from types import SimpleNamespace

from app.core.chunking import split_text
from app.core.document import assemble
from app.core.markdown import parse_blocks, parse_inline, plain_text, sentences
from app.core.outline import parse_outline_reply
from app.core.retrieval import RetrievedChunk
from app.core.writer import resolve_citations, strip_title_heading


def src(n: int) -> RetrievedChunk:
    return RetrievedChunk(n, f"doc{n}", f"file{n}.pdf", "pdf", f"Page {n}", f"text of source {n}", 0.5)


# ---------- chunking ----------


def test_short_text_is_one_chunk():
    assert split_text("Hello world.") == ["Hello world."]
    assert split_text("   ") == []


def test_long_text_splits_with_overlap():
    text = " ".join(f"Sentence number {i} talks about topic {i}." for i in range(200))
    chunks = split_text(text, max_chars=500, overlap=100)
    assert len(chunks) > 5 and all(len(c) <= 500 for c in chunks)
    assert chunks[1].split()[0] in chunks[0]  # the next chunk starts inside the previous one's tail


def test_overlong_sentence_is_cut():
    chunks = split_text("x" * 2500, max_chars=1000, overlap=0)
    assert [len(c) for c in chunks] == [1000, 1000, 500]


# ---------- citations ----------


def test_resolve_citations_numbers_by_first_use():
    text, cites = resolve_citations("A [3]. B [1]. C [3].", [src(1), src(2), src(3)])
    assert text == "A [^1]. B [^2]. C [^1]."
    assert [(c["number"], c["filename"]) for c in cites] == [(1, "file3.pdf"), (2, "file1.pdf")]


def test_resolve_citations_handles_variants_and_invalid():
    text, cites = resolve_citations("A [1, 2]. B [^2][^2]. C [7].", [src(1), src(2)])
    assert text == "A [^1][^2]. B [^2]. C."
    assert len(cites) == 2


def test_strip_title_heading():
    assert strip_title_heading("## Executive Summary\nBody", "Executive Summary") == "Body"
    assert strip_title_heading("**Executive Summary:**\nBody", "Executive Summary") == "Body"
    assert strip_title_heading("Body first", "Executive Summary") == "Body first"


# ---------- markdown ----------


def test_parse_blocks():
    blocks = parse_blocks("### Drivers\nLine one\ncontinues.\n\n- a\n* b\n1. first")
    assert [(b.kind, b.text) for b in blocks] == [
        ("heading", "Drivers"),
        ("paragraph", "Line one continues."),
        ("bullet", "a"),
        ("bullet", "b"),
        ("number", "first"),
    ]


def test_parse_inline_attaches_citations():
    runs = parse_inline("Revenue grew **12%** [^1].")
    assert [(r.text, r.bold, r.citation) for r in runs] == [
        ("Revenue grew ", False, False),
        ("12%", True, False),
        ("1", False, True),
        (".", False, False),
    ]
    assert plain_text("Revenue grew **12%** [^1].") == "Revenue grew 12% [1]."


def test_sentences_keep_citations():
    assert sentences("One fact.[^1] Another fact [^2]. Third.") == ["One fact.[^1]", "Another fact [^2].", "Third."]


# ---------- outline replies ----------


def test_parse_outline_reply_accepts_fenced_json_and_fixes_length():
    reply = parse_outline_reply('Here:\n```json\n{"message": "ok", "sections": [{"title": "A", "length": "LONG"}, {"title": "B", "length": "huge"}]}\n```')
    assert [(s.title, s.length) for s in reply.sections] == [("A", "long"), ("B", "medium")]


# ---------- document assembly ----------


def test_assemble_renumbers_across_sections_and_dedupes():
    def section(position, content, citations):
        return SimpleNamespace(position=position, title=f"S{position}", content=content, citations=citations)

    a = section(0, "X [^1]. Y [^2].", [
        {"number": 1, "document_id": "d1", "filename": "a.pdf", "location": "Page 1"},
        {"number": 2, "document_id": "d2", "filename": "b.pdf", "location": "Page 9"},
    ])
    b = section(1, "Z [^1]. W [^2][^9].", [
        {"number": 1, "document_id": "d2", "filename": "b.pdf", "location": "Page 9"},  # same as a's [^2]
        {"number": 2, "document_id": "d3", "filename": "c.pdf", "location": "Slide 2"},
    ])
    empty = section(2, "", [])
    doc = assemble(SimpleNamespace(name="T", description="", sections=[b, empty, a][::-1]))
    assert [s.text for s in doc.sections] == ["X [^1]. Y [^2].", "Z [^2]. W [^3].", ""]
    assert [(r.number, r.filename) for r in doc.references] == [(1, "a.pdf"), (2, "b.pdf"), (3, "c.pdf")]
    assert doc.has_content
