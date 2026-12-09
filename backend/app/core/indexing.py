"""Background processing of uploaded documents: extract -> chunk -> embed -> index."""

import logging

from sqlalchemy import select, update

from app.core.chunking import split_text
from app.core.embeddings import get_embedder
from app.core.ingestion import IngestionError, ingestion_service
from app.core.sources import location_from_metadata
from app.core.vector_store import get_index
from app.db import SessionLocal
from app.models import Chunk, Document, Section

logger = logging.getLogger(__name__)


def process_document(document_id: str) -> None:
    """Run in a background thread after upload. Leaves the document 'ready' or 'failed'."""
    with SessionLocal() as db:
        doc = db.get(Document, document_id)
        if doc is None:  # deleted before processing started
            return
        doc.status, doc.error = "processing", None
        db.commit()

        try:
            pieces = ingestion_service.extract(doc.stored_path, doc.id, doc.filename, doc.file_type)
            chunks: list[Chunk] = []
            for piece in pieces:
                location = location_from_metadata(piece.metadata)
                for text in split_text(piece.text):
                    chunks.append(
                        Chunk(project_id=doc.project_id, document_id=doc.id, position=len(chunks), text=text, location=location)
                    )
            if not chunks:
                raise IngestionError("No text could be extracted from this file")

            db.add_all(chunks)
            db.flush()  # assigns chunk ids, used as vector ids

            embedder = get_embedder()
            vectors = embedder.encode([c.text for c in chunks])
            get_index(doc.project_id, embedder.dim).add([c.id for c in chunks], vectors)

            doc.status, doc.chunk_count = "ready", len(chunks)
            db.commit()
            logger.info("Indexed %s: %d chunks", doc.filename, len(chunks))
        except Exception as exc:  # noqa: BLE001  - any failure is shown on the document
            db.rollback()
            message = str(exc) if isinstance(exc, IngestionError) else f"Processing failed: {exc}"
            logger.warning("Failed to process %s: %s", document_id, exc)
            db.execute(update(Document).where(Document.id == document_id).values(status="failed", error=message, chunk_count=0))
            db.commit()


def remove_document_vectors(project_id: str, chunk_ids: list[int]) -> None:
    if chunk_ids:
        get_index(project_id, get_embedder().dim).remove(chunk_ids)


def fail_interrupted_documents() -> int:
    """At start-up, documents left mid-processing by a restart are marked failed so they can be retried."""
    with SessionLocal() as db:
        stuck = db.scalars(select(Document).where(Document.status.in_(["queued", "processing"]))).all()
        for doc in stuck:
            doc.status, doc.error = "failed", "Interrupted by a server restart. Retry to process it again."
        db.commit()
        return len(stuck)


def reset_interrupted_sections() -> int:
    """Sections left 'generating' by a restart go back to their previous state."""
    with SessionLocal() as db:
        stuck = db.scalars(select(Section).where(Section.status == "generating")).all()
        for section in stuck:
            section.status = "done" if section.content.strip() else "empty"
        db.commit()
        return len(stuck)
