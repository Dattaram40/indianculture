"""Retrieval-augmented generation pipeline for IndianCulture AI."""
import shutil
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional
import config
from embeddings import EmbeddingGenerator
from vector_store import FAISSVectorStore
from utils.citations import format_source_citation
from utils.source_validator import compute_file_hash

class RAGPipeline:
    def __init__(self):
        self._embedder = None
        self._vector_store = None
        self._gemini_client = None

    def _get_embedder(self):
        if self._embedder is None: self._embedder = EmbeddingGenerator(config.EMBEDDING_MODEL_NAME)
        return self._embedder

    def _get_vector_store(self):
        if self._vector_store is None:
            self._vector_store = FAISSVectorStore(
                config.FAISS_INDEX_FILE,
                config.FAISS_METADATA_FILE,
                config.EMBEDDING_DIMENSION,
                config.EMBEDDING_MODEL_NAME,
            )
        return self._vector_store

    def _get_gemini_client(self):
        if not config.GEMINI_API_KEY: raise ValueError("GEMINI_API_KEY is missing. Add your key to .env.")
        if self._gemini_client is None:
            from google import genai
            self._gemini_client = genai.Client(api_key=config.GEMINI_API_KEY)
        return self._gemini_client

    def is_index_ready(self):
        vs = self._get_vector_store(); return bool(vs.index is not None and vs.index.ntotal > 0)

    def get_knowledge_base_stats(self):
        stats = self._get_vector_store().get_stats()
        stats["index_ready"] = stats["total_chunks"] > 0
        stats["categories"] = stats.pop("category_distribution")
        return stats

    @staticmethod
    def _gemini_error_message(exc: Exception) -> str:
        message = str(exc)
        if config.GEMINI_API_KEY:
            message = message.replace(config.GEMINI_API_KEY, "[REDACTED]")
        status = getattr(exc, "status_code", None) or getattr(exc, "code", None)
        lowered = message.lower()
        if status in (401, 403) or any(term in lowered for term in ("api key", "api_key", "unauthorized", "permission denied")):
            return "Gemini authentication failed. Check GEMINI_API_KEY and the API key's access in Google AI Studio."
        if status == 404 or "not_found" in lowered or "model not found" in lowered:
            return (f"Gemini model '{config.DEFAULT_GEMINI_MODEL}' is unavailable to this API key. "
                    "Choose a model available to your key in Google AI Studio and update GEMINI_MODEL.")
        if status == 429 or "quota" in lowered or "resource_exhausted" in lowered or "rate limit" in lowered:
            return "Gemini quota or rate limit reached. Check the project's quota and billing, then retry."
        if any(term in lowered for term in ("timeout", "timed out", "connection", "network")):
            return "Could not reach the Gemini API. Check the network connection and retry."
        return f"Gemini API request failed: {message}"

    def test_gemini_connection(self):
        """Verify the configured model and API key with a real, minimal generation request."""
        try:
            response = self._get_gemini_client().interactions.create(
                model=config.DEFAULT_GEMINI_MODEL,
                input="Reply with the single word OK.",
            )
            output_text = getattr(response, "output_text", None)
            if not output_text or not output_text.strip():
                raise RuntimeError("Gemini returned an empty response.")
            return {"success": True, "message": f"Gemini responded using {config.DEFAULT_GEMINI_MODEL}."}
        except Exception as exc:
            return {"success": False, "message": self._gemini_error_message(exc)}

    def retrieve_context(self, query: str, top_k: int = config.TOP_K_RETRIEVAL, category: Optional[str] = None):
        if not query or not query.strip():
            return []
        vector_store = self._get_vector_store()
        if vector_store.load_error:
            raise RuntimeError(vector_store.load_error)
        if not self.is_index_ready(): return []
        raw = vector_store.search(self._get_embedder().encode_text(query), top_k=top_k,
                                  score_threshold=config.SIMILARITY_THRESHOLD, category_filter=category)
        return [{"score": r["score"], "text": r["text"], "chunk_id": r["chunk_id"], **r["metadata"]} for r in raw]

    def generate_answer(self, query: str, chat_history: Optional[List[Dict[str, str]]] = None,
                        category: Optional[str] = None, top_k: int = config.TOP_K_RETRIEVAL):
        result = {"answer": "", "sources": [], "retrieved_chunks": [], "query": query, "error": None}
        try: chunks = self.retrieve_context(query, top_k, category)
        except Exception as exc:
            result.update(answer=f"Knowledge-base retrieval failed: {exc}", error=str(exc)); return result
        result["retrieved_chunks"] = chunks
        seen = set()
        for chunk in chunks:
            key = (chunk.get("filename"), chunk.get("page_number"))
            if key not in seen:
                seen.add(key)
                result["sources"].append(format_source_citation(chunk))
        if not chunks:
            result["answer"] = "I could not find sufficient information about this topic in the IndianCulture AI knowledge base. Add or index a relevant PDF and try again."
            return result
        context = "\n\n---\n\n".join(
            f"[Source {i}] {c.get('title', c.get('filename'))} | Page {c.get('page_number', '?')}\n{c['text']}"
            for i, c in enumerate(chunks, 1))
        history = "\n".join(f"{m.get('role','user')}: {m.get('content','')}" for m in (chat_history or [])[-6:])
        prompt = f"Retrieved passages:\n{context}\n\nRecent conversation:\n{history}\n\nQuestion: {query}\nAnswer using only supported evidence and cite source title and page."
        try:
            response = self._get_gemini_client().interactions.create(
                model=config.DEFAULT_GEMINI_MODEL,
                system_instruction=config.SYSTEM_PROMPT,
                input=prompt,
            )
            answer = getattr(response, "output_text", None)
            if not answer or not answer.strip(): raise RuntimeError("Gemini returned an empty response.")
            result["answer"] = answer
        except Exception as exc:
            result["error"] = self._gemini_error_message(exc)
            result["answer"] = result["error"]
        return result

    def index_new_document(
        self,
        pdf_path: str,
        metadata: Optional[Dict[str, Any]] = None,
        progress_callback: Optional[Callable[[str], None]] = None,
    ):
        from document_loader import DocumentLoader

        source = Path(pdf_path)
        if not source.exists(): return {"success": False, "message": f"File not found: {source}", "chunks_added": 0}
        meta = metadata or {}; category = meta.get("category", "other")
        if category not in config.CATEGORIES: category = "other"
        try:
            safe_name = source.name.replace("..", "_")
            target = config.DOCUMENTS_DIR / category / safe_name
            target.parent.mkdir(parents=True, exist_ok=True)
            digest = compute_file_hash(source)
            doc_id = f"{category}_{Path(safe_name).stem}"
            doc_meta = {"category": category, "title": meta.get("title", source.stem),
                        "publisher": meta.get("publisher", "User-provided PDF"), "url": meta.get("url", ""),
                        "doc_id": doc_id, "sha256": digest}
            if progress_callback:
                progress_callback("Validating and extracting the PDF...")
            loader = DocumentLoader(
                documents_dir=config.DOCUMENTS_DIR,
                extracted_text_dir=config.EXTRACTED_TEXT_DIR,
                manifest_path=config.DOCUMENT_MANIFEST_PATH,
            )
            ok, message, chunks = loader.process_single_pdf(source, doc_metadata=doc_meta, force_reextract=True)
            if not ok or not chunks:
                return {"success": False, "message": message or "No extractable text found.", "chunks_added": 0}
            for chunk in chunks:
                chunk["metadata"]["source_sha256"] = digest
            embedder, store = self._get_embedder(), self._get_vector_store()
            if store.load_error:
                return {"success": False, "message": store.load_error, "chunks_added": 0}
            if progress_callback:
                progress_callback(f"Generating embeddings for {len(chunks)} chunks...")
            vectors = embedder.encode_documents([c["text"] for c in chunks])
            if source.resolve() != target.resolve():
                shutil.copy2(source, target)
            loader.save_manifest_entry(safe_name, doc_meta)
            store.replace_document(doc_id, vectors, chunks)
            return {"success": True, "message": f"Indexed {len(chunks)} text chunks from '{target.name}'.", "chunks_added": len(chunks), "category": category}
        except (OSError, ValueError, RuntimeError) as exc:
            return {"success": False, "message": f"PDF indexing failed: {exc}", "chunks_added": 0}
