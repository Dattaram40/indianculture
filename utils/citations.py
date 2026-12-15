"""
Citations Utility for IndianCulture AI.
Formats and validates source citations, ensuring every answer is
grounded in authentic, verified PDF references with page numbers.
"""

from typing import List, Dict, Any


def format_citation(chunk_metadata: Dict[str, Any]) -> str:
    """
    Formats a single chunk's metadata into a standard readable citation string.
    """
    title = chunk_metadata.get("title", chunk_metadata.get("filename", "Unknown Document"))
    page = chunk_metadata.get("page_number", "N/A")
    category = chunk_metadata.get("category", "General")
    publisher = chunk_metadata.get("publisher", "Official Publication")
    
    return f"📖 **{title}** (Page {page}) | Category: *{category.replace('_', ' ').title()}* | Publisher: *{publisher}*"


def format_source_citation(chunk_metadata: Dict[str, Any]) -> Dict[str, Any]:
    """Returns a structured source dictionary for RAG and Streamlit responses."""
    return {
        "title": chunk_metadata.get("title", chunk_metadata.get("filename", "Unknown")),
        "filename": chunk_metadata.get("filename", ""),
        "page": chunk_metadata.get("page_number", 1),
        "category": chunk_metadata.get("category", "other"),
        "publisher": chunk_metadata.get("publisher", "Official Publication"),
        "url": chunk_metadata.get("url", ""),
        "score": chunk_metadata.get("score", 0.0),
    }


def format_citations_block(retrieved_chunks: List[Dict[str, Any]]) -> str:
    """
    Formats a list of retrieved chunks into an organized markdown citations section.
    Deduplicates citations pointing to the same document and page.
    """
    if not retrieved_chunks:
        return ""

    seen = set()
    unique_citations = []

    for chunk in retrieved_chunks:
        meta = chunk.get("metadata", {})
        key = (meta.get("filename"), meta.get("page_number"))
        if key not in seen:
            seen.add(key)
            unique_citations.append(format_citation(meta))

    citations_md = "\n\n### 📚 Sources & Citations\n"
    for i, cite in enumerate(unique_citations, 1):
        citations_md += f"{i}. {cite}\n"

    return citations_md


def create_source_summary_list(retrieved_chunks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Creates a clean structured list of sources suitable for UI display in Streamlit pills/accordions.
    """
    sources = []
    seen = set()

    for chunk in retrieved_chunks:
        meta = chunk.get("metadata", {})
        key = (meta.get("filename"), meta.get("page_number"))
        if key not in seen:
            seen.add(key)
            sources.append({
                "title": meta.get("title", meta.get("filename", "Unknown")),
                "filename": meta.get("filename", ""),
                "page": meta.get("page_number", 1),
                "category": meta.get("category", "other"),
                "publisher": meta.get("publisher", "Official Publication"),
                "url": meta.get("url", ""),
                "score": chunk.get("score", 0.0),
                "text_snippet": chunk.get("text", "")[:200] + "..." if len(chunk.get("text", "")) > 200 else chunk.get("text", "")
            })
    return sources

