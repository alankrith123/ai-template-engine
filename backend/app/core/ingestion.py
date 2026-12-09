"""Extract text from uploaded files.

Each extractor returns DocumentChunk objects: one per page, slide, sheet,
paragraph or transcript segment, with metadata saying where the text came from.
OCR (images) and transcription (audio/video) are optional extras that load on
first use, so a plain install starts fast.
"""

import csv
import logging
import os
import tempfile
import threading
from typing import Any

logger = logging.getLogger(__name__)

# Extension -> file type. Legacy binary formats (.ppt, .xls, .doc) are not
# readable by the libraries used here, so they are rejected up front.
FILE_TYPES: dict[str, str] = {
    ".pdf": "pdf",
    ".pptx": "pptx",
    ".xlsx": "excel",
    ".csv": "csv",
    ".docx": "docx",
    ".txt": "text",
    ".md": "text",
    ".jpg": "image",
    ".jpeg": "image",
    ".png": "image",
    ".bmp": "image",
    ".mp3": "audio",
    ".wav": "audio",
    ".m4a": "audio",
    ".mp4": "video",
    ".mov": "video",
    ".avi": "video",
}


def file_type_for(filename: str) -> str | None:
    return FILE_TYPES.get(os.path.splitext(filename)[1].lower())


class DocumentChunk:
    """A piece of text and where it came from."""

    def __init__(self, doc_id: str, text: str, metadata: dict[str, Any]):
        self.doc_id = doc_id
        self.text = text
        self.metadata = metadata

    def to_dict(self) -> dict[str, Any]:
        return {"doc_id": self.doc_id, "text": self.text, "metadata": self.metadata}


class IngestionError(Exception):
    """The file could not be read (corrupt, encrypted, or a missing optional extra)."""


class IngestionService:
    def __init__(self) -> None:
        self._ocr = None
        self._whisper = None
        self._lock = threading.Lock()

    # ---------- public ----------

    def ingest_file(self, file_path: str, file_id: str, filename: str, file_type: str) -> list[DocumentChunk]:
        """Original API used by the legacy upload endpoint: errors become an empty list."""
        try:
            return self.extract(file_path, file_id, filename, file_type)
        except Exception as exc:  # noqa: BLE001
            logger.warning("Could not ingest %s: %s", filename, exc)
            return []

    def extract(self, file_path: str, file_id: str, filename: str, file_type: str) -> list[DocumentChunk]:
        """Extract chunks, raising IngestionError with a readable message on failure."""
        extractor = {
            "pdf": self._pdf,
            "pptx": self._pptx,
            "excel": self._excel,
            "csv": self._csv,
            "docx": self._docx,
            "text": self._text,
            "image": self._image,
            "audio": self._audio_video,
            "video": self._audio_video,
        }.get(file_type)
        if extractor is None:
            raise IngestionError(f"Unsupported file type: {file_type}")
        base = {"type": file_type, "filename": filename, "source_path": file_path}
        return [DocumentChunk(file_id, text, {**base, **meta}) for text, meta in extractor(file_path, file_type)]

    # ---------- extractors: yield (text, location metadata) ----------

    def _pdf(self, path: str, _type: str):
        import fitz  # PyMuPDF

        try:
            with fitz.open(path) as doc:
                if doc.needs_pass:
                    raise IngestionError("The PDF is password-protected")
                pages = [(page.get_text().strip(), {"page": i + 1}) for i, page in enumerate(doc)]
        except IngestionError:
            raise
        except Exception as exc:  # noqa: BLE001  - fall back to pdfplumber for odd files
            logger.info("PyMuPDF failed on %s (%s); trying pdfplumber", path, exc)
            import pdfplumber

            try:
                with pdfplumber.open(path) as pdf:
                    pages = [((p.extract_text() or "").strip(), {"page": i + 1}) for i, p in enumerate(pdf.pages)]
            except Exception as exc2:  # noqa: BLE001
                raise IngestionError("The file couldn't be read as a PDF (it may be damaged)") from exc2
        found = [(t, m) for t, m in pages if t]
        if not found and pages:
            raise IngestionError("No text found in the PDF (it may be a scan; OCR for PDFs isn't supported yet)")
        return found

    def _pptx(self, path: str, _type: str):
        from pptx import Presentation

        out = []
        for i, slide in enumerate(Presentation(path).slides):
            parts = [shape.text.strip() for shape in slide.shapes if getattr(shape, "has_text_frame", False) and shape.text.strip()]
            if slide.has_notes_slide and slide.notes_slide.notes_text_frame.text.strip():
                parts.append("Notes: " + slide.notes_slide.notes_text_frame.text.strip())
            if parts:
                out.append(("\n".join(parts), {"slide": i + 1}))
        return out

    def _excel(self, path: str, _type: str):
        import openpyxl

        out = []
        workbook = openpyxl.load_workbook(path, data_only=True, read_only=True)
        try:
            for sheet in workbook.worksheets:
                rows = sheet.iter_rows(values_only=True, max_row=2000)
                text = _rows_to_text(rows)
                if text:
                    out.append((text, {"sheet": sheet.title}))
        finally:
            workbook.close()
        return out

    def _csv(self, path: str, _type: str):
        with open(path, newline="", encoding="utf-8-sig", errors="replace") as f:
            rows = list(csv.reader(f))[:2000]
        text = _rows_to_text(rows)
        return [(text, {"sheet": "CSV"})] if text else []

    def _docx(self, path: str, _type: str):
        from docx import Document

        doc = Document(path)
        out = [(p.text.strip(), {"paragraph": i + 1}) for i, p in enumerate(doc.paragraphs) if p.text.strip()]
        for t, table in enumerate(doc.tables):
            text = _rows_to_text([cell.text for cell in row.cells] for row in table.rows)
            if text:
                out.append((text, {"table": t + 1}))
        return out

    def _text(self, path: str, _type: str):
        with open(path, encoding="utf-8", errors="replace") as f:
            content = f.read()
        paragraphs = [p.strip() for p in content.split("\n\n") if p.strip()]
        return [(p, {"paragraph": i + 1}) for i, p in enumerate(paragraphs)]

    def _image(self, path: str, _type: str):
        ocr = self._get_ocr()
        import numpy as np
        from PIL import Image

        result = ocr.ocr(np.array(Image.open(path).convert("RGB")), cls=True)
        words = [info[1][0] for line in (result or []) if line for info in line if len(info) >= 2 and info[1][1] > 0.7]
        return [(" ".join(words), {})] if words else []

    def _audio_video(self, path: str, file_type: str):
        model = self._get_whisper()
        audio_path = path
        if file_type == "video":
            import ffmpeg

            fd, audio_path = tempfile.mkstemp(suffix=".wav")
            os.close(fd)
            ffmpeg.input(path).output(audio_path, acodec="pcm_s16le", ac=1, ar="16000").overwrite_output().run(quiet=True)
        try:
            segments, _info = model.transcribe(audio_path, beam_size=5)
            return [
                (s.text.strip(), {"timestamp": f"{_mmss(s.start)}-{_mmss(s.end)}", "start_time": s.start, "end_time": s.end})
                for s in segments
                if s.text.strip()
            ]
        finally:
            if audio_path != path:
                os.unlink(audio_path)

    # ---------- optional models, loaded on first use ----------

    def _get_ocr(self):
        with self._lock:
            if self._ocr is None:
                try:
                    import paddleocr
                except ImportError as exc:
                    raise IngestionError("Image text needs the optional OCR extra (pip install -r requirements-optional.txt)") from exc
                self._ocr = paddleocr.PaddleOCR(use_angle_cls=True, lang="en")
            return self._ocr

    def _get_whisper(self):
        with self._lock:
            if self._whisper is None:
                try:
                    import faster_whisper
                except ImportError as exc:
                    raise IngestionError("Audio and video need the optional transcription extra (pip install -r requirements-optional.txt)") from exc
                self._whisper = faster_whisper.WhisperModel("base", device="cpu")
            return self._whisper


def _rows_to_text(rows) -> str:
    """Turn table rows into 'Header: value; Header: value' lines."""
    rows = [[("" if v is None else str(v)).strip() for v in row] for row in rows]
    rows = [r for r in rows if any(r)]
    if not rows:
        return ""
    headers = [h or f"Column {i + 1}" for i, h in enumerate(rows[0])]
    lines = []
    for row in rows[1:]:
        pairs = [f"{h}: {v}" for h, v in zip(headers, row) if v]
        if pairs:
            lines.append("; ".join(pairs))
    return "\n".join(lines) if lines else " | ".join(headers)


def _mmss(seconds: float) -> str:
    seconds = int(seconds)
    return f"{seconds // 60:02d}:{seconds % 60:02d}"


ingestion_service = IngestionService()
