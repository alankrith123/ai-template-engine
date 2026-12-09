"""One FAISS index per project, keyed by chunk id, saved next to the project's files."""

import threading
from pathlib import Path

import faiss
import numpy as np

from app.config import settings


class ProjectIndex:
    def __init__(self, path: Path, dim: int):
        self.path = path
        self.dim = dim
        self.lock = threading.RLock()
        if path.exists():
            index = faiss.read_index(str(path))
            if index.d != dim:  # embedding model changed: start over, documents must be re-indexed
                index = self._empty()
            self.index = index
        else:
            self.index = self._empty()

    def _empty(self):
        return faiss.IndexIDMap2(faiss.IndexFlatIP(self.dim))

    @property
    def size(self) -> int:
        return int(self.index.ntotal)

    def add(self, ids: list[int], vectors: np.ndarray) -> None:
        if not ids:
            return
        with self.lock:
            self.index.add_with_ids(np.asarray(vectors, dtype="float32"), np.asarray(ids, dtype="int64"))
            self._save()

    def remove(self, ids: list[int]) -> None:
        if not ids:
            return
        with self.lock:
            self.index.remove_ids(np.asarray(ids, dtype="int64"))
            self._save()

    def search(self, vector: np.ndarray, k: int) -> list[tuple[int, float]]:
        with self.lock:
            if self.size == 0:
                return []
            scores, ids = self.index.search(np.asarray(vector, dtype="float32").reshape(1, -1), min(k, self.size))
        return [(int(i), float(s)) for i, s in zip(ids[0], scores[0]) if i != -1]

    def vectors(self, ids: list[int]) -> np.ndarray:
        with self.lock:
            return np.vstack([self.index.reconstruct(int(i)) for i in ids]) if ids else np.zeros((0, self.dim), "float32")

    def _save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        faiss.write_index(self.index, str(tmp))
        tmp.replace(self.path)  # atomic: a crash never leaves a half-written index


_indexes: dict[str, ProjectIndex] = {}
_registry_lock = threading.Lock()


def get_index(project_id: str, dim: int) -> ProjectIndex:
    with _registry_lock:
        index = _indexes.get(project_id)
        if index is None or index.dim != dim:
            index = ProjectIndex(settings.project_dir(project_id) / "index.faiss", dim)
            _indexes[project_id] = index
        return index


def drop_index(project_id: str) -> None:
    with _registry_lock:
        _indexes.pop(project_id, None)
