"""Persistent FAISS vector store with aligned chunk text and metadata."""
import pickle
from pathlib import Path
from typing import Any, Dict, List, Optional
import faiss
import numpy as np

class FAISSVectorStore:
    def __init__(
        self,
        index_path: Path,
        metadata_path: Path,
        dimension: int = 384,
        embedding_model: Optional[str] = None,
    ):
        self.index_path, self.metadata_path = Path(index_path), Path(metadata_path)
        self.dimension = dimension
        self.embedding_model = embedding_model
        self.index: Optional[faiss.Index] = None
        self.chunks_metadata: List[Dict[str, Any]] = []
        self.load_error: Optional[str] = None
        self.load()

    def _initialize_empty_index(self):
        self.index = faiss.IndexFlatIP(self.dimension)
        self.chunks_metadata = []

    def load(self) -> bool:
        index_exists, metadata_exists = self.index_path.exists(), self.metadata_path.exists()
        if not index_exists and not metadata_exists:
            self.load_error = None
            self._initialize_empty_index(); return False
        if index_exists != metadata_exists:
            self.load_error = "FAISS index and metadata must both exist; rebuild the knowledge base."
            self._initialize_empty_index()
            return False
        try:
            index = faiss.read_index(str(self.index_path))
            with self.metadata_path.open("rb") as handle:
                saved_metadata = pickle.load(handle)
            if isinstance(saved_metadata, dict):
                metadata = saved_metadata.get("chunks")
                saved_model = saved_metadata.get("embedding_model")
                if self.embedding_model and saved_model != self.embedding_model:
                    raise ValueError(
                        f"Index uses embedding model {saved_model!r}, not {self.embedding_model!r}; rebuild it."
                    )
                if saved_metadata.get("dimension") not in (None, self.dimension):
                    raise ValueError(
                        f"Index metadata dimension {saved_metadata['dimension']} does not match {self.dimension}."
                    )
            elif isinstance(saved_metadata, list) and not self.embedding_model:
                metadata = saved_metadata
            else:
                raise ValueError("metadata is missing its embedding model; rebuild the knowledge base")
            if not isinstance(metadata, list):
                raise ValueError("metadata must contain a list of chunk records")
            if index.d != self.dimension or index.ntotal != len(metadata):
                raise ValueError("FAISS index and metadata are inconsistent")
            self.index, self.chunks_metadata = index, metadata
            self.load_error = None
            return True
        except Exception as exc:
            self.load_error = f"Could not load FAISS index: {exc}"
            self._initialize_empty_index(); return False

    def save(self):
        self.index_path.parent.mkdir(parents=True, exist_ok=True)
        if self.index is None: self._initialize_empty_index()
        index_tmp = self.index_path.with_suffix(self.index_path.suffix + ".tmp")
        tmp = self.metadata_path.with_suffix(self.metadata_path.suffix + ".tmp")
        faiss.write_index(self.index, str(index_tmp))
        with tmp.open("wb") as handle:
            pickle.dump(
                {
                    "embedding_model": self.embedding_model,
                    "dimension": self.dimension,
                    "chunks": self.chunks_metadata,
                },
                handle,
            )
        index_tmp.replace(self.index_path)
        tmp.replace(self.metadata_path)
        self.load_error = None

    def add_chunks(self, embeddings: np.ndarray, chunks_data: List[Dict[str, Any]], save_after: bool = True):
        if not chunks_data: return
        vectors = np.asarray(embeddings, dtype=np.float32)
        if vectors.ndim != 2 or vectors.shape != (len(chunks_data), self.dimension):
            raise ValueError(f"Expected embeddings shape ({len(chunks_data)}, {self.dimension}); got {vectors.shape}")
        if not np.isfinite(vectors).all(): raise ValueError("Embeddings contain non-finite values")
        faiss.normalize_L2(vectors)
        if self.index is None: self._initialize_empty_index()
        self.index.add(np.ascontiguousarray(vectors))
        self.chunks_metadata.extend(chunks_data)
        if save_after: self.save()

    def replace_document(self, doc_id: str, embeddings: np.ndarray, chunks_data: List[Dict[str, Any]]):
        vectors = np.asarray(embeddings, dtype=np.float32).copy()
        if vectors.ndim != 2 or vectors.shape != (len(chunks_data), self.dimension):
            raise ValueError(f"Expected embeddings shape ({len(chunks_data)}, {self.dimension}); got {vectors.shape}")
        if not np.isfinite(vectors).all(): raise ValueError("Embeddings contain non-finite values")

        old_index, old_metadata = self.index, self.chunks_metadata
        keep_indices = [
            i for i, chunk in enumerate(old_metadata)
            if chunk.get("metadata", {}).get("doc_id") != doc_id
        ]
        kept_metadata = [old_metadata[i] for i in keep_indices]
        kept_vectors = (
            old_index.reconstruct_n(0, old_index.ntotal)[keep_indices]
            if old_index is not None and keep_indices
            else np.empty((0, self.dimension), dtype=np.float32)
        )
        faiss.normalize_L2(vectors)
        replacement_index = faiss.IndexFlatIP(self.dimension)
        if len(kept_vectors):
            replacement_index.add(np.ascontiguousarray(kept_vectors, dtype=np.float32))
        if len(vectors):
            replacement_index.add(np.ascontiguousarray(vectors))
        self.index = replacement_index
        self.chunks_metadata = kept_metadata + chunks_data
        try:
            self.save()
        except Exception:
            self.index, self.chunks_metadata = old_index, old_metadata
            raise

    def search(self, query_embedding: np.ndarray, top_k: int = 5, score_threshold: float = 0.0,
               category_filter: Optional[str] = None) -> List[Dict[str, Any]]:
        if top_k <= 0 or self.index is None or self.index.ntotal == 0: return []
        query = np.asarray(query_embedding, dtype=np.float32).reshape(1, -1)
        if query.shape[1] != self.dimension: raise ValueError("Query embedding dimension mismatch")
        faiss.normalize_L2(query)
        candidate_k = self.index.ntotal if category_filter else min(top_k, self.index.ntotal)
        scores, indices = self.index.search(np.ascontiguousarray(query), candidate_k)
        results = []
        for score, idx in zip(scores[0], indices[0]):
            if idx < 0 or score < score_threshold: continue
            chunk = self.chunks_metadata[int(idx)]
            meta = chunk.get("metadata", {})
            if category_filter and meta.get("category") != category_filter: continue
            results.append({"score": float(score), "chunk_id": chunk.get("chunk_id", ""),
                            "text": chunk.get("text", ""), "metadata": meta})
            if len(results) >= top_k: break
        return results

    def get_existing_doc_ids(self):
        return {c.get("metadata", {}).get("doc_id") for c in self.chunks_metadata if c.get("metadata", {}).get("doc_id")}

    def get_existing_filenames(self):
        return {c.get("metadata", {}).get("filename") for c in self.chunks_metadata if c.get("metadata", {}).get("filename")}

    def get_existing_document_hashes(self):
        hashes = {}
        for chunk in self.chunks_metadata:
            metadata = chunk.get("metadata", {})
            doc_id = metadata.get("doc_id")
            if doc_id:
                hashes.setdefault(doc_id, set()).add(metadata.get("source_sha256"))
        return {
            doc_id: next(iter(values)) if len(values) == 1 else None
            for doc_id, values in hashes.items()
        }

    def get_stats(self):
        docs, cats = set(), {}
        for chunk in self.chunks_metadata:
            meta = chunk.get("metadata", {})
            docs.add(meta.get("doc_id") or meta.get("filename"))
            cat = meta.get("category", "other"); cats[cat] = cats.get(cat, 0) + 1
        docs.discard(None)
        return {"total_chunks": len(self.chunks_metadata), "total_documents": len(docs),
                "dimension": self.dimension, "category_distribution": cats, "index_type": "IndexFlatIP",
                "embedding_model": self.embedding_model, "load_error": self.load_error}

    def remove_document(self, doc_id: str):
        """Rebuild the flat index without chunks belonging to doc_id."""
        kept = [c for c in self.chunks_metadata if c.get("metadata", {}).get("doc_id") != doc_id]
        if len(kept) == len(self.chunks_metadata): return
        old_vectors = self.index.reconstruct_n(0, self.index.ntotal) if self.index and self.index.ntotal else np.empty((0, self.dimension), dtype=np.float32)
        keep_indices = [i for i, c in enumerate(self.chunks_metadata) if c.get("metadata", {}).get("doc_id") != doc_id]
        vectors = old_vectors[keep_indices] if keep_indices else np.empty((0, self.dimension), dtype=np.float32)
        self._initialize_empty_index()
        if len(kept): self.index.add(np.ascontiguousarray(vectors, dtype=np.float32))
        self.chunks_metadata = kept
        self.save()

    def clear(self):
        self._initialize_empty_index(); self.save()
