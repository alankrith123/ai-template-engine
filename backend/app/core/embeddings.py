"""Text embeddings for semantic search.

EMBEDDING_MODEL selects a sentence-transformers model (default all-MiniLM-L6-v2).
The special value "hashing" uses a fast, dependency-free bag-of-words embedder:
handy for tests and offline demos, much weaker for real search.
"""

import hashlib
import re
import threading
from functools import lru_cache
from typing import Protocol

import numpy as np

from app.config import settings


class Embedder(Protocol):
    dim: int

    def encode(self, texts: list[str]) -> np.ndarray:
        """Return L2-normalized float32 vectors, one row per text."""
        ...


def _normalize(vectors: np.ndarray) -> np.ndarray:
    vectors = np.asarray(vectors, dtype="float32")
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    return vectors / np.maximum(norms, 1e-12)


class SentenceTransformerEmbedder:
    def __init__(self, model_name: str):
        from sentence_transformers import SentenceTransformer

        self._model = SentenceTransformer(model_name)
        self.dim = int(self._model.get_sentence_embedding_dimension())
        self._lock = threading.Lock()  # the model isn't safe to call from several threads at once

    def encode(self, texts: list[str]) -> np.ndarray:
        if not texts:
            return np.zeros((0, self.dim), dtype="float32")
        with self._lock:
            vectors = self._model.encode(texts, convert_to_numpy=True, batch_size=32, show_progress_bar=False)
        return _normalize(vectors)


class HashingEmbedder:
    """Hashes words (and word pairs) into a fixed-size vector."""

    def __init__(self, dim: int = 512):
        self.dim = dim

    def encode(self, texts: list[str]) -> np.ndarray:
        out = np.zeros((len(texts), self.dim), dtype="float32")
        for row, text in enumerate(texts):
            words = re.findall(r"[a-z0-9]+", text.lower())
            for token in words + [f"{a}_{b}" for a, b in zip(words, words[1:])]:
                digest = int(hashlib.md5(token.encode()).hexdigest()[:8], 16)
                out[row, digest % self.dim] += 1.0
        return _normalize(out)


_lock = threading.Lock()


@lru_cache(maxsize=1)
def _load(model_name: str) -> Embedder:
    if model_name == "hashing":
        return HashingEmbedder()
    return SentenceTransformerEmbedder(model_name)


def get_embedder() -> Embedder:
    with _lock:  # load the model once even if several uploads arrive together
        return _load(settings.embedding_model)
