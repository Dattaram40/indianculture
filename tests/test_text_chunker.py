import pytest

from utils.text_chunker import split_text_into_chunks, chunk_document_pages

def test_chunker_returns_content():
    text = ("Indian cultural heritage includes many languages, traditions and art forms. " * 30).strip()
    chunks = split_text_into_chunks(text, chunk_size=300, chunk_overlap=40, min_chunk_length=30)
    assert chunks
    assert all(isinstance(chunk, str) and chunk.strip() for chunk in chunks)

def test_page_metadata_is_preserved():
    pages = [{"page_number": 7, "text": "This is a useful heritage passage. " * 10}]
    result = chunk_document_pages(pages, {"doc_id": "sample", "filename": "sample.pdf", "category": "history"}, chunk_size=500)
    assert result
    assert result[0]["metadata"]["page_number"] == 7
    assert result[0]["metadata"]["filename"] == "sample.pdf"

def test_chunker_rejects_invalid_size_and_overlap():
    with pytest.raises(ValueError, match="chunk_size"):
        split_text_into_chunks("heritage", chunk_size=0)
    with pytest.raises(ValueError, match="chunk_overlap"):
        split_text_into_chunks("heritage", chunk_size=100, chunk_overlap=100)
