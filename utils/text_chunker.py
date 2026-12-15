"""
Text Chunker Utility for IndianCulture AI.
Splits extracted document text into semantically coherent chunks
with configurable character length, overlap, and complete metadata retention.
"""

import re
from typing import List, Dict, Any


def split_text_into_chunks(
    text: str,
    chunk_size: int = 850,
    chunk_overlap: int = 120,
    min_chunk_length: int = 100,
) -> List[str]:
    """
    Splits text into chunks of roughly `chunk_size` characters with `chunk_overlap`
    attempting to break cleanly at paragraph and sentence boundaries.
    """
    if chunk_size <= 0:
        raise ValueError("chunk_size must be greater than zero")
    if chunk_overlap < 0 or chunk_overlap >= chunk_size:
        raise ValueError("chunk_overlap must be between zero and chunk_size - 1")
    if not text or len(text.strip()) < min_chunk_length:
        return [text.strip()] if text and len(text.strip()) > 20 else []

    text = re.sub(r"\s+", " ", text).strip()
    if len(text) <= chunk_size:
        return [text]

    # Break text into sentence segments
    sentences = re.split(r"(?<=[.!?])\s+", text)
    chunks = []
    current_chunk = []
    current_len = 0

    for sent in sentences:
        sent = sent.strip()
        if not sent:
            continue

        sent_len = len(sent)

        # If a single sentence is larger than chunk_size, split by punctuation or words
        if sent_len > chunk_size:
            if current_chunk:
                chunks.append(" ".join(current_chunk))
                current_chunk = []
                current_len = 0

            # Sub-split long sentence
            words = sent.split(" ")
            sub_chunk = []
            sub_len = 0
            for w in words:
                if sub_len + len(w) + 1 > chunk_size and sub_chunk:
                    chunks.append(" ".join(sub_chunk))
                    # Apply overlap from the tail
                    overlap_words = sub_chunk[-max(1, int(chunk_overlap / 15)):]
                    sub_chunk = list(overlap_words)
                    sub_len = sum(len(x) + 1 for x in sub_chunk)

                sub_chunk.append(w)
                sub_len += len(w) + 1

            if sub_chunk and sub_len >= min_chunk_length:
                chunks.append(" ".join(sub_chunk))
            continue

        if current_len + sent_len + 1 > chunk_size and current_chunk:
            combined = " ".join(current_chunk)
            chunks.append(combined)

            # Keep trailing sentences for overlap
            overlap_chunk = []
            overlap_len = 0
            for prev_sent in reversed(current_chunk):
                if overlap_len + len(prev_sent) + 1 <= chunk_overlap:
                    overlap_chunk.insert(0, prev_sent)
                    overlap_len += len(prev_sent) + 1
                else:
                    break

            current_chunk = list(overlap_chunk)
            current_len = sum(len(x) + 1 for x in current_chunk)

        current_chunk.append(sent)
        current_len += sent_len + 1

    if current_chunk:
        combined = " ".join(current_chunk).strip()
        if len(combined) >= min_chunk_length:
            chunks.append(combined)

    return chunks


def chunk_document_pages(
    pages_data: List[Dict[str, Any]],
    document_metadata: Dict[str, Any],
    chunk_size: int = 850,
    chunk_overlap: int = 120,
) -> List[Dict[str, Any]]:
    """
    Takes per-page extracted data and produces structured chunk objects.
    Each chunk retains page number, title, filename, category, publisher, and url.
    """
    structured_chunks = []
    chunk_counter = 0

    for page_info in pages_data:
        page_num = page_info.get("page_number", 1)
        page_text = page_info.get("text", "")

        raw_chunks = split_text_into_chunks(
            page_text,
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
        )

        for raw_c in raw_chunks:
            chunk_id = f"{document_metadata.get('doc_id', 'doc')}_p{page_num}_c{chunk_counter}"
            chunk_obj = {
                "chunk_id": chunk_id,
                "text": raw_c,
                "metadata": {
                    "doc_id": document_metadata.get("doc_id", ""),
                    "filename": document_metadata.get("filename", ""),
                    "title": document_metadata.get("title", ""),
                    "category": document_metadata.get("category", "other"),
                    "publisher": document_metadata.get("publisher", "Official Publication"),
                    "url": document_metadata.get("url", ""),
                    "page_number": page_num,
                    "source_sha256": document_metadata.get("sha256", ""),
                    "char_count": len(raw_c),
                }
            }
            structured_chunks.append(chunk_obj)
            chunk_counter += 1

    return structured_chunks

