"""Find the passages of a project's documents that best match a query."""

from dataclasses import dataclass

import numpy as np
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.embeddings import get_embedder
from app.core.sources import format_location
from app.core.vector_store import get_index
from app.models import Chunk, Document


@dataclass
class RetrievedChunk:
    chunk_id: int
    document_id: str
    filename: str
    file_type: str
    location: str
    text: str
    score: float


def retrieve(
    db: Session,
    project_id: str,
    query: str,
    k: int = 6,
    document_ids: list[str] | None = None,
    diversity: float = 0.3,
    min_score: float = 0.15,
) -> list[RetrievedChunk]:
    """Top-k passages, re-ranked with maximal marginal relevance so they don't all say the same thing.

    diversity=0 is pure relevance; higher values favour passages unlike those already picked.
    Passages scoring below min_score (cosine similarity) are treated as unrelated and dropped.
    """
    query = query.strip()
    if not query:
        return []
    embedder = get_embedder()
    index = get_index(project_id, embedder.dim)
    if index.size == 0:
        return []

    query_vec = embedder.encode([query])[0]
    # Over-fetch so filtering by document still leaves enough candidates.
    candidates = index.search(query_vec, k * (8 if document_ids else 4))
    if not candidates:
        return []

    ids = [cid for cid, _ in candidates]
    rows = db.execute(
        select(Chunk, Document.filename, Document.file_type)
        .join(Document, Document.id == Chunk.document_id)
        .where(Chunk.id.in_(ids), Document.status == "ready")
    ).all()
    by_id = {chunk.id: (chunk, filename, file_type) for chunk, filename, file_type in rows}
    allowed = set(document_ids) if document_ids else None
    candidates = [
        (cid, s)
        for cid, s in candidates
        if s >= min_score and cid in by_id and (allowed is None or by_id[cid][0].document_id in allowed)
    ]
    if not candidates:
        return []

    picked = _mmr([cid for cid, _ in candidates], dict(candidates), index.vectors([cid for cid, _ in candidates]), k, diversity)
    scores = dict(candidates)
    results = []
    for cid in picked:
        chunk, filename, file_type = by_id[cid]
        results.append(
            RetrievedChunk(
                chunk_id=cid,
                document_id=chunk.document_id,
                filename=filename,
                file_type=file_type,
                location=format_location(chunk.location),
                text=chunk.text,
                score=round(scores[cid], 4),
            )
        )
    return results


def _mmr(ids: list[int], relevance: dict[int, float], vectors: np.ndarray, k: int, diversity: float) -> list[int]:
    chosen: list[int] = []
    chosen_rows: list[int] = []
    remaining = list(range(len(ids)))
    while remaining and len(chosen) < k:
        best_row, best_score = remaining[0], -1e9
        for row in remaining:
            redundancy = max((float(vectors[row] @ vectors[c]) for c in chosen_rows), default=0.0)
            score = (1 - diversity) * relevance[ids[row]] - diversity * redundancy
            if score > best_score:
                best_row, best_score = row, score
        chosen.append(ids[best_row])
        chosen_rows.append(best_row)
        remaining.remove(best_row)
    return chosen
