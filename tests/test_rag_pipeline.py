from importlib.util import find_spec
from pathlib import Path
from types import SimpleNamespace

import numpy as np

import config
from embeddings import EmbeddingGenerator
from rag import RAGPipeline
from document_loader import DocumentLoader
from utils.citations import format_source_citation
from utils.pdf_extractor import extract_pdf_pages
from vector_store import FAISSVectorStore


PROJECT_DIR = Path(__file__).resolve().parents[1]
NIOS_PDF = PROJECT_DIR / "data" / "documents" / "history" / "NIOS_Indian_Culture_and_Heritage.pdf"


def test_project_modules_import():
    import document_loader
    import web_collector

    assert find_spec("app") is not None
    assert document_loader.DocumentLoader is not None
    assert web_collector.WebPDFCollector is not None


def test_extracts_nios_pdf_page_by_page():
    success, message, pages, stats = extract_pdf_pages(NIOS_PDF)

    assert success, message
    assert stats["total_pages"] == 331
    assert pages[2]["page_number"] == 3
    assert "CULTURE: AN INTRODUCTION" in pages[2]["text"]
    assert pages[2]["char_count"] == len(pages[2]["text"])


def test_document_discovery_handles_nested_category_folders(tmp_path):
    nested_pdf = tmp_path / "documents" / "history" / "regional" / "chronicle.pdf"
    nested_pdf.parent.mkdir(parents=True)
    nested_pdf.write_bytes(b"placeholder")
    loader = DocumentLoader(
        documents_dir=tmp_path / "documents",
        extracted_text_dir=tmp_path / "extracted",
        manifest_path=tmp_path / "manifest.json",
    )

    discovered = loader.discover_documents()

    assert len(discovered) == 1
    assert discovered[0]["category"] == "history"
    assert discovered[0]["doc_id"] == "history_regional_chronicle"


def test_embedding_generator_returns_float32_vectors(monkeypatch):
    class FakeModel:
        def encode(self, texts, **kwargs):
            assert kwargs["normalize_embeddings"]
            if isinstance(texts, str):
                return np.ones(384, dtype=np.float64)
            count = len(texts) if isinstance(texts, list) else 1
            return np.ones((count, 384), dtype=np.float64)

    generator = EmbeddingGenerator("test-model")
    monkeypatch.setattr(
        "embeddings.get_embedding_model",
        lambda model_name: FakeModel() if model_name == generator.model_name else None,
    )

    query = generator.encode_text("Indian culture")
    documents = generator.encode_documents(["culture", "heritage"])

    assert query.shape == (384,)
    assert documents.shape == (2, 384)
    assert query.dtype == np.float32
    assert documents.dtype == np.float32


def test_faiss_save_load_search_category_and_page_metadata(tmp_path):
    index_path = tmp_path / "index.faiss"
    metadata_path = tmp_path / "metadata.pkl"
    chunks = [
        {
            "chunk_id": "history-p9",
            "text": "Indian cultural heritage passage.",
            "metadata": {
                "doc_id": "nios",
                "filename": "nios.pdf",
                "title": "Indian Culture and Heritage",
                "category": "history",
                "page_number": 9,
                "source_sha256": "abc",
            },
        },
        {
            "chunk_id": "festival-p2",
            "text": "Festival passage.",
            "metadata": {"doc_id": "festival", "category": "festivals", "page_number": 2},
        },
    ]
    vectors = np.zeros((2, 384), dtype=np.float32)
    vectors[0, 0] = 1
    vectors[1, 1] = 1
    store = FAISSVectorStore(index_path, metadata_path)
    store.add_chunks(vectors, chunks)

    loaded = FAISSVectorStore(index_path, metadata_path, embedding_model=None)
    result = loaded.search(vectors[0], top_k=1, category_filter="history")

    assert loaded.index.ntotal == 2
    assert result[0]["metadata"]["page_number"] == 9
    assert result[0]["metadata"]["filename"] == "nios.pdf"
    assert format_source_citation(result[0]["metadata"])["page"] == 9
    assert loaded.get_stats()["total_documents"] == 2


def test_vector_store_rejects_different_embedding_model(tmp_path):
    index_path = tmp_path / "index.faiss"
    metadata_path = tmp_path / "metadata.pkl"
    store = FAISSVectorStore(index_path, metadata_path, embedding_model="model-a")
    store.add_chunks(
        np.ones((1, 384), dtype=np.float32),
        [{"chunk_id": "chunk", "text": "text", "metadata": {"doc_id": "doc"}}],
    )

    loaded = FAISSVectorStore(index_path, metadata_path, embedding_model="model-b")

    assert loaded.load_error
    assert "model-a" in loaded.load_error


def test_vector_store_reports_incomplete_saved_index(tmp_path):
    index_path = tmp_path / "index.faiss"
    index_path.write_bytes(b"partial")

    store = FAISSVectorStore(index_path, tmp_path / "metadata.pkl")

    assert store.index.ntotal == 0
    assert store.load_error


def test_upload_indexes_and_replaces_pdf_without_duplicate_chunks(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DOCUMENTS_DIR", tmp_path / "documents")
    monkeypatch.setattr(config, "EXTRACTED_TEXT_DIR", tmp_path / "extracted")
    monkeypatch.setattr(config, "DOCUMENT_MANIFEST_PATH", tmp_path / "manifest.json")
    monkeypatch.setattr(config, "FAISS_INDEX_FILE", tmp_path / "faiss" / "index.faiss")
    monkeypatch.setattr(config, "FAISS_METADATA_FILE", tmp_path / "faiss" / "metadata.pkl")

    class FakeEmbedder:
        def encode_documents(self, texts):
            vectors = np.zeros((len(texts), 384), dtype=np.float32)
            vectors[:, 0] = 1
            return vectors

    source = tmp_path / "upload.pdf"
    source.write_bytes(NIOS_PDF.read_bytes())
    pipeline = RAGPipeline()
    pipeline._embedder = FakeEmbedder()

    first = pipeline.index_new_document(str(source), {"category": "history", "title": "NIOS source"})
    first_stats = pipeline.get_knowledge_base_stats()
    second = pipeline.index_new_document(str(source), {"category": "history", "title": "NIOS source"})
    second_stats = RAGPipeline().get_knowledge_base_stats()

    assert first["success"], first["message"]
    assert second["success"], second["message"]
    assert first_stats["total_documents"] == 1
    assert second_stats["total_documents"] == 1
    assert second_stats["total_chunks"] == first_stats["total_chunks"]
    assert (config.DOCUMENTS_DIR / "history" / source.name).is_file()


def test_invalid_upload_is_rejected_without_copying(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DOCUMENTS_DIR", tmp_path / "documents")
    monkeypatch.setattr(config, "EXTRACTED_TEXT_DIR", tmp_path / "extracted")
    monkeypatch.setattr(config, "DOCUMENT_MANIFEST_PATH", tmp_path / "manifest.json")
    source = tmp_path / "not-a-pdf.pdf"
    source.write_bytes(b"not a PDF" + b" " * 2048)

    result = RAGPipeline().index_new_document(str(source), {"category": "history"})

    assert not result["success"]
    assert "PDF" in result["message"]
    assert not (config.DOCUMENTS_DIR / "history" / source.name).exists()


def test_answer_keeps_page_citation_when_gemini_request_fails():
    pipeline = RAGPipeline()

    def retrieve_context(query, top_k, category):
        assert query == "Explain Bharatanatyam."
        assert top_k == config.TOP_K_RETRIEVAL
        assert category is None
        return [
            {
                "text": "Bharatanatyam is a classical dance form.",
                "filename": "nios.pdf",
                "title": "Indian Culture and Heritage",
                "page_number": 141,
                "category": "dance_and_music",
                "publisher": "NIOS",
            }
        ]

    pipeline.retrieve_context = retrieve_context

    class FailingInteractions:
        def create(self, **kwargs):
            assert kwargs["model"] == config.DEFAULT_GEMINI_MODEL
            raise RuntimeError("404 NOT_FOUND")

    pipeline._get_gemini_client = lambda: type("Client", (), {"interactions": FailingInteractions()})()

    result = pipeline.generate_answer("Explain Bharatanatyam.")

    assert result["error"]
    assert result["sources"][0]["page"] == 141
    assert "unavailable" in result["answer"].lower()


def test_answer_uses_gemini_interactions_api_and_cites_retrieved_page():
    pipeline = RAGPipeline()

    def retrieve_context(query, top_k, category):
        assert query == "Explain Bharatanatyam."
        assert top_k == config.TOP_K_RETRIEVAL
        assert category is None
        return [
            {
                "text": "Bharatanatyam is a classical dance form.",
                "filename": "nios.pdf",
                "title": "Indian Culture and Heritage",
                "page_number": 141,
                "category": "dance_and_music",
                "publisher": "NIOS",
            }
        ]

    pipeline.retrieve_context = retrieve_context

    class FakeInteractions:
        def create(self, **kwargs):
            assert kwargs["model"] == config.DEFAULT_GEMINI_MODEL
            assert "system_instruction" in kwargs
            assert "Bharatanatyam" in kwargs["input"]
            return SimpleNamespace(output_text="Bharatanatyam is a classical dance form (Indian Culture and Heritage, page 141).")

    pipeline._get_gemini_client = lambda: SimpleNamespace(interactions=FakeInteractions())

    result = pipeline.generate_answer("Explain Bharatanatyam.")

    assert result["error"] is None
    assert "page 141" in result["answer"].lower()
    assert result["sources"][0]["page"] == 141


def test_gemini_errors_are_friendly_and_do_not_include_key(monkeypatch):
    monkeypatch.setattr(config, "GEMINI_API_KEY", "never-print-this")
    pipeline = RAGPipeline()

    auth_error = pipeline._gemini_error_message(RuntimeError("401 invalid API key never-print-this"))

    class QuotaError(Exception):
        status_code = 429

    quota_error = pipeline._gemini_error_message(QuotaError("Too many requests"))

    assert "authentication failed" in auth_error.lower()
    assert "never-print-this" not in auth_error
    assert "quota" in quota_error.lower()


def test_blank_query_returns_no_retrieval():
    assert RAGPipeline().retrieve_context("   ") == []
