"""
Embeddings Module for IndianCulture AI.
Wraps sentence-transformers (all-MiniLM-L6-v2) to generate normalized 384-dimensional
dense vector embeddings for semantic search in FAISS.
"""

from typing import List
import numpy as np

_EMBEDDING_MODEL = None


def get_embedding_model(model_name: str = "sentence-transformers/all-MiniLM-L6-v2"):
    """
    Lazy-loads and caches the SentenceTransformer model to prevent redundant reloads.
    """
    global _EMBEDDING_MODEL
    if _EMBEDDING_MODEL is None:
        try:
            from sentence_transformers import SentenceTransformer
            _EMBEDDING_MODEL = SentenceTransformer(model_name)
        except Exception as e:
            raise RuntimeError(f"Failed to load embedding model '{model_name}': {e}")
    return _EMBEDDING_MODEL


class EmbeddingGenerator:
    """
    Generates normalized embeddings for text chunks and queries.
    """
    def __init__(self, model_name: str = "sentence-transformers/all-MiniLM-L6-v2"):
        self.model_name = model_name
        self.dimension = 384

    def encode_text(self, text: str) -> np.ndarray:
        """
        Generates a 1D normalized float32 vector embedding for a single text string.
        """
        model = get_embedding_model(self.model_name)
        emb = model.encode(text, convert_to_numpy=True, normalize_embeddings=True)
        return emb.astype(np.float32)

    def encode_documents(
        self, texts: List[str], batch_size: int = 32, show_progress_bar: bool = False
    ) -> np.ndarray:
        """
        Generates 2D normalized float32 matrix embeddings for a list of text strings.
        Shape: (num_texts, 384)
        """
        if not texts:
            return np.empty((0, self.dimension), dtype=np.float32)

        model = get_embedding_model(self.model_name)
        embeddings = model.encode(
            texts,
            batch_size=batch_size,
            show_progress_bar=show_progress_bar,
            convert_to_numpy=True,
            normalize_embeddings=True,
        )
        return embeddings.astype(np.float32)

