"""
CLI Script: Build or Update FAISS Vector Knowledge Base from Authentic Cultural PDFs.
Usage:
    python scripts/build_knowledge_base.py [--rebuild]
"""

import sys
import time
from pathlib import Path

# Add project root to sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

import config
from document_loader import DocumentLoader
from embeddings import EmbeddingGenerator
from vector_store import FAISSVectorStore


def build_knowledge_base(rebuild: bool = False):
    print("=" * 65)
    print(" IndianCulture AI: RAG Vector Knowledge Base Builder")
    print(f" Mode: {'FULL REBUILD' if rebuild else 'INCREMENTAL UPDATE'}")
    print(f" Embedding Model: {config.EMBEDDING_MODEL_NAME}")
    print(f" Vector Database: FAISS (FlatIP - Cosine Similarity)")
    print("=" * 65)

    vector_store = FAISSVectorStore(
        index_path=config.FAISS_INDEX_FILE,
        metadata_path=config.FAISS_METADATA_FILE,
        dimension=config.EMBEDDING_DIMENSION,
        embedding_model=config.EMBEDDING_MODEL_NAME,
    )

    if vector_store.load_error and not rebuild:
        raise RuntimeError(
            f"{vector_store.load_error} Run this script with --rebuild to recreate it."
        )

    if rebuild:
        print("[KnowledgeBase] Resetting existing FAISS index...")
        vector_store.clear()

    existing_hashes = vector_store.get_existing_document_hashes()
    if existing_hashes and not rebuild:
        print(f"[KnowledgeBase] Existing index contains chunks from {len(existing_hashes)} documents.")

    # 1. Discover and process documents
    print("[KnowledgeBase] Discovering and processing cultural PDFs...")
    loader = DocumentLoader()
    result = loader.process_all_documents()

    all_chunks = result["chunks"]
    print(f"[KnowledgeBase] Discovered {result['total_discovered']} PDFs, "
          f"extracted {result['total_pages']} pages, {result['total_characters']:,} characters.")
    for failed_doc in result["failed_docs"]:
        print(f"[KnowledgeBase] Failed to process {failed_doc['filename']}: {failed_doc['reason']}")

    new_chunks = []
    changed_doc_ids = set()
    for chunk in all_chunks:
        metadata = chunk.get("metadata", {})
        doc_id = metadata.get("doc_id")
        source_hash = metadata.get("source_sha256")
        if not rebuild and doc_id in existing_hashes and existing_hashes[doc_id] == source_hash:
            continue
        if not rebuild and doc_id in existing_hashes:
            changed_doc_ids.add(doc_id)
        new_chunks.append(chunk)
    if not rebuild:
        print(f"[KnowledgeBase] {len(new_chunks)} new or changed chunks to index.")

    if not new_chunks:
        print("[KnowledgeBase] Knowledge base is already up to date! No new chunks to index.")
        stats = vector_store.get_stats()
        print(f"Total Cultural Documents: {stats['total_documents']}")
        print(f"Total Vectors in Index: {stats['total_chunks']}")
        return vector_store

    # 2. Generate embeddings
    print(f"[KnowledgeBase] Generating embeddings for {len(new_chunks)} chunks with {config.EMBEDDING_MODEL_NAME}...")
    start_time = time.time()
    embedder = EmbeddingGenerator(model_name=config.EMBEDDING_MODEL_NAME)

    texts = [c["text"] for c in new_chunks]
    # Encode in batches
    embeddings = embedder.encode_documents(texts, batch_size=64, show_progress_bar=True)
    elapsed = time.time() - start_time
    print(f"[KnowledgeBase] Embeddings generated in {elapsed:.2f} seconds ({len(new_chunks)/(max(0.1, elapsed)):.1f} chunks/sec).")

    # 3. Add to FAISS Vector Store
    print("[KnowledgeBase] Adding vectors to FAISS index...")
    for doc_id in changed_doc_ids:
        vector_store.remove_document(doc_id)
    vector_store.add_chunks(embeddings, new_chunks, save_after=True)

    stats = vector_store.get_stats()
    print("\n" + "=" * 65)
    print(" Knowledge Base Build Summary")
    print("=" * 65)
    print(f"Total Vectors in FAISS Index:    {stats['total_chunks']}")
    print(f"Total Cultural Documents:       {stats['total_documents']}")
    print(f"Vector Dimensions:              {stats['dimension']}")
    print(f"Index Location:                 {config.FAISS_INDEX_FILE}")
    print(f"Metadata Location:              {config.FAISS_METADATA_FILE}")
    print("\nCategory Distribution in Vector Index:")
    for cat, cnt in stats["category_distribution"].items():
        print(f"  - {cat.replace('_', ' ').title():20}: {cnt} chunks")
    print("=" * 65)

    return vector_store


if __name__ == "__main__":
    rebuild_flag = "--rebuild" in sys.argv
    build_knowledge_base(rebuild=rebuild_flag)

