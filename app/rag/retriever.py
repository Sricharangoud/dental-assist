import json
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional

import faiss
import numpy as np
from sentence_transformers import SentenceTransformer

from app.rag.chunker import KBChunk, load_kb_chunks


@dataclass
class RetrievedChunk:
    """A retrieved knowledge base chunk with its cosine similarity score."""

    chunk_id: str
    source: str
    category: str
    text: str
    score: float


class VectorRetriever:
    """FAISS-backed dense retriever using sentence-transformers."""

    def __init__(
        self,
        embedding_model: str = "all-MiniLM-L6-v2",
        kb_dir: str = "data/kb",
        index_dir: str = "data/faiss_index",
    ) -> None:
        self.embedding_model_name = embedding_model
        self.kb_dir = Path(kb_dir)
        self.index_dir = Path(index_dir)
        self._model: Optional[SentenceTransformer] = None
        self._index: Optional[faiss.Index] = None
        self._chunks: List[KBChunk] = []

    @property
    def chunk_count(self) -> int:
        return len(self._chunks)

    def _get_model(self) -> SentenceTransformer:
        if self._model is None:
            self._model = SentenceTransformer(self.embedding_model_name)
        return self._model

    def _encode(self, texts: List[str]) -> np.ndarray:
        model = self._get_model()
        embeddings = model.encode(texts, normalize_embeddings=True, convert_to_numpy=True)
        return np.asarray(embeddings, dtype=np.float32)

    def build_index(self) -> int:
        """Chunk KB markdown files, embed them, and persist FAISS index + metadata."""
        self._chunks = load_kb_chunks(self.kb_dir)
        if not self._chunks:
            raise ValueError(f"No chunks found in KB directory: {self.kb_dir}")

        embeddings = self._encode([c.text for c in self._chunks])
        dim = embeddings.shape[1]
        index = faiss.IndexFlatIP(dim)
        index.add(embeddings)
        self._index = index

        self.index_dir.mkdir(parents=True, exist_ok=True)
        faiss.write_index(index, str(self.index_dir / "index.faiss"))
        meta_path = self.index_dir / "chunks.json"
        meta_path.write_text(
            json.dumps([c.to_dict() for c in self._chunks], indent=2),
            encoding="utf-8",
        )
        return len(self._chunks)

    def load_or_build(self) -> int:
        """Load persisted FAISS index if available, otherwise build from KB."""
        index_file = self.index_dir / "index.faiss"
        meta_file = self.index_dir / "chunks.json"
        if index_file.exists() and meta_file.exists():
            self._index = faiss.read_index(str(index_file))
            raw_chunks = json.loads(meta_file.read_text(encoding="utf-8"))
            self._chunks = [KBChunk(**item) for item in raw_chunks]
            return len(self._chunks)
        return self.build_index()

    def retrieve(self, query: str, top_k: int = 4) -> List[RetrievedChunk]:
        """Retrieve top-k most similar KB chunks for a query string."""
        if self._index is None or not self._chunks:
            self.load_or_build()

        query_vec = self._encode([query])
        k = min(top_k, len(self._chunks))
        scores, indices = self._index.search(query_vec, k)

        results: List[RetrievedChunk] = []
        for score, idx in zip(scores[0], indices[0]):
            if idx < 0 or idx >= len(self._chunks):
                continue
            chunk = self._chunks[idx]
            results.append(
                RetrievedChunk(
                    chunk_id=chunk.chunk_id,
                    source=chunk.source,
                    category=chunk.category,
                    text=chunk.text,
                    score=float(score),
                )
            )
        return results
