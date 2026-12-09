"""Write an assembled document to DOCX (report) or PPTX (16:9 slide deck)."""

from datetime import datetime
from pathlib import Path

from docx import Document as DocxDocument
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt, RGBColor
from pptx import Presentation
from pptx.dml.color import RGBColor as PptxRGB
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR
from pptx.util import Inches
from pptx.util import Pt as PptxPt

from app.core.document import AssembledDocument, reference_label
from app.core.markdown import Block, parse_blocks, parse_inline, plain_text, sentences

ACCENT = (0x4F, 0x46, 0xE5)  # indigo
MUTED = (0x6B, 0x72, 0x80)
INK = (0x11, 0x18, 0x27)


# ---------------------------------------------------------------- DOCX


def write_docx(doc: AssembledDocument, path: Path) -> None:
    d = DocxDocument()
    styles = d.styles
    styles["Normal"].font.name = "Calibri"
    styles["Normal"].font.size = Pt(11)
    for name in ("Title", "Heading 1", "Heading 2", "Heading 3"):
        styles[name].font.color.rgb = RGBColor(*INK)

    d.core_properties.title = doc.title
    d.core_properties.subject = doc.description[:250]
    d.core_properties.created = datetime.now()

    title = d.add_paragraph(doc.title, style="Title")
    title.alignment = WD_ALIGN_PARAGRAPH.LEFT
    if doc.description:
        p = d.add_paragraph(doc.description)
        p.runs[0].font.size = Pt(13)
        p.runs[0].font.color.rgb = RGBColor(*MUTED)
    meta = d.add_paragraph(datetime.now().strftime("%d %B %Y"))
    meta.runs[0].font.color.rgb = RGBColor(*MUTED)

    for section in doc.sections:
        d.add_heading(section.title, level=1)
        if not section.text:
            p = d.add_paragraph("Not written yet.")
            p.runs[0].italic = True
            p.runs[0].font.color.rgb = RGBColor(*MUTED)
            continue
        for block in parse_blocks(section.text):
            _docx_block(d, block)

    if doc.references:
        d.add_heading("References", level=1)
        for ref in doc.references:
            p = d.add_paragraph(style="List Number")
            p.add_run(reference_label(ref))
            if ref.snippet:
                quote = p.add_run(f"\n“{ref.snippet}”")
                quote.italic = True
                quote.font.size = Pt(9)
                quote.font.color.rgb = RGBColor(*MUTED)

    path.parent.mkdir(parents=True, exist_ok=True)
    d.save(str(path))


def _docx_block(d, block: Block) -> None:
    if block.kind == "heading":
        d.add_heading(plain_text(block.text, keep_citations=False), level=2 if block.level <= 2 else 3)
        return
    style = {"bullet": "List Bullet", "number": "List Number"}.get(block.kind)
    p = d.add_paragraph(style=style) if style else d.add_paragraph()
    for run in parse_inline(block.text):
        r = p.add_run(run.text)
        if run.citation:
            r.font.superscript = True
            r.font.color.rgb = RGBColor(*ACCENT)
        r.bold, r.italic = run.bold or None, run.italic or None


# ---------------------------------------------------------------- PPTX

SLIDE_W, SLIDE_H = Inches(13.333), Inches(7.5)
BULLETS_PER_SLIDE = 6
MAX_SLIDES_PER_SECTION = 2
REFS_PER_SLIDE = 8


def write_pptx(doc: AssembledDocument, path: Path) -> None:
    prs = Presentation()
    prs.slide_width, prs.slide_height = SLIDE_W, SLIDE_H
    blank = prs.slide_layouts[6]

    # Title slide
    slide = prs.slides.add_slide(blank)
    _rect(slide, 0, 0, SLIDE_W, SLIDE_H, ACCENT)
    _text(slide, Inches(0.9), Inches(2.3), Inches(11.5), Inches(1.6), doc.title, 44, bold=True, color=(255, 255, 255))
    subtitle = doc.description or "Generated report"
    _text(slide, Inches(0.9), Inches(3.9), Inches(11.5), Inches(1.0), subtitle, 20, color=(0xE0, 0xE7, 0xFF))
    _text(slide, Inches(0.9), Inches(6.4), Inches(11.5), Inches(0.5), datetime.now().strftime("%d %B %Y"), 14, color=(0xC7, 0xD2, 0xFE))

    # Agenda
    if len(doc.sections) > 1:
        slide = _content_slide(prs, blank, "Agenda")
        _bullets(slide, [f"{i}.  {s.title}" for i, s in enumerate(doc.sections, 1)], size=22, plain=True)

    # One or two slides per section; the full text goes in the speaker notes
    for section in doc.sections:
        points = _section_points(section.text) if section.text else []
        pages = [points[i : i + BULLETS_PER_SLIDE] for i in range(0, len(points), BULLETS_PER_SLIDE)][:MAX_SLIDES_PER_SECTION] or [[]]
        for n, page in enumerate(pages):
            slide = _content_slide(prs, blank, section.title + (" (cont.)" if n else ""))
            if page:
                _bullets(slide, page)
            else:
                _text(slide, Inches(0.8), Inches(1.8), Inches(11.7), Inches(1), "Not written yet.", 20, italic=True, color=MUTED)
            if section.text:
                slide.notes_slide.notes_text_frame.text = "\n\n".join(plain_text(b.text) for b in parse_blocks(section.text))

    # References
    for i in range(0, len(doc.references), REFS_PER_SLIDE):
        slide = _content_slide(prs, blank, "References" + (" (cont.)" if i else ""))
        refs = doc.references[i : i + REFS_PER_SLIDE]
        _bullets(slide, [f"[{r.number}] {reference_label(r)}" for r in refs], size=16, plain=True)

    path.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(path))


def _section_points(text: str) -> list[str]:
    points = []
    for block in parse_blocks(text):
        if block.kind == "heading":
            continue
        if block.kind in ("bullet", "number"):
            points.append(block.text)
        else:
            points.extend(sentences(block.text))
    return [_shorten(p) for p in points if plain_text(p, keep_citations=False)]


def _shorten(text: str, limit: int = 190) -> str:
    if len(plain_text(text)) <= limit:
        return text
    cut = text[:limit].rsplit(" ", 1)[0]
    return cut.rstrip(",;:") + "…"


def _content_slide(prs, layout, title: str):
    slide = prs.slides.add_slide(layout)
    _rect(slide, 0, 0, Inches(0.18), SLIDE_H, ACCENT)
    _text(slide, Inches(0.8), Inches(0.45), Inches(11.7), Inches(0.9), title, 32, bold=True, color=INK)
    _rect(slide, Inches(0.8), Inches(1.35), Inches(1.2), Inches(0.06), ACCENT)
    return slide


def _bullets(slide, items: list[str], size: int = 20, plain: bool = False) -> None:
    box = slide.shapes.add_textbox(Inches(0.8), Inches(1.75), Inches(11.7), Inches(5.3))
    frame = box.text_frame
    frame.word_wrap = True
    for i, item in enumerate(items):
        p = frame.paragraphs[0] if i == 0 else frame.add_paragraph()
        p.space_after = PptxPt(10)
        bullet = p.add_run()
        bullet.text = "" if plain else "•  "
        bullet.font.color.rgb = PptxRGB(*ACCENT)
        bullet.font.size = PptxPt(size)
        for run in [] if plain else parse_inline(item):
            r = p.add_run()
            if run.citation:
                r.text = f" [{run.text}]"
                r.font.size = PptxPt(max(size - 8, 10))
                r.font.color.rgb = PptxRGB(*MUTED)
            else:
                r.text = run.text
                r.font.size = PptxPt(size)
                r.font.bold, r.font.italic = run.bold or None, run.italic or None
                r.font.color.rgb = PptxRGB(*INK)
        if plain:
            r = p.add_run()
            r.text = item
            r.font.size = PptxPt(size)
            r.font.color.rgb = PptxRGB(*INK)


def _rect(slide, left, top, width, height, rgb) -> None:
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, left, top, width, height)
    shape.fill.solid()
    shape.fill.fore_color.rgb = PptxRGB(*rgb)
    shape.line.fill.background()


def _text(slide, left, top, width, height, text, size, bold=False, italic=False, color=INK) -> None:
    box = slide.shapes.add_textbox(left, top, width, height)
    frame = box.text_frame
    frame.word_wrap = True
    frame.vertical_anchor = MSO_ANCHOR.TOP
    run = frame.paragraphs[0].add_run()
    run.text = text
    run.font.size = PptxPt(size)
    run.font.bold, run.font.italic = bold or None, italic or None
    run.font.color.rgb = PptxRGB(*color)
