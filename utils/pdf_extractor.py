"""
PDF Text Extractor Utility for IndianCulture AI.
Extracts text page-by-page from PDFs using pypdf,
handles whitespace cleaning, page preservation, header/footer noise removal,
and saves extracted text into JSON format in data/extracted_text/.
"""

import json
import re
from pathlib import Path
from typing import Dict, Any, List, Tuple
import pypdf

from utils.source_validator import validate_pdf_file


def clean_extracted_text(text: str) -> str:
    """
    Cleans raw extracted text:
    - Normalizes non-standard spaces and line breaks.
    - Strips recurring control characters.
    - Fixes hyphenated line breaks (e.g. 'cul- \n ture' -> 'culture').
    - Collapses multiple blank lines.
    """
    if not text:
        return ""

    # Fix hyphenated words at line breaks
    text = re.sub(r"(\w+)-\s*\n\s*(\w+)", r"\1\2", text)

    # Normalize carriage returns and tabs
    text = text.replace("\r\n", "\n").replace("\r", "\n").replace("\t", " ")

    # Collapse excessive spaces
    text = re.sub(r"[ ]{2,}", " ", text)

    # Collapse excessive line breaks (more than two)
    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip()


def extract_pdf_pages(file_path: Path) -> Tuple[bool, str, List[Dict[str, Any]], Dict[str, Any]]:
    """
    Extracts text page-by-page from a PDF document.
    
    Returns:
        (success, message, pages_data, stats)
        where pages_data = [{"page_number": int, "text": str, "char_count": int, "is_empty": bool}]
        and stats = {"total_pages": int, "total_chars": int, "empty_pages_count": int}
    """
    is_valid, val_msg, _ = validate_pdf_file(file_path)
    if not is_valid:
        return False, val_msg, [], {}

    pages_data = []
    total_chars = 0
    empty_pages = 0

    try:
        reader = pypdf.PdfReader(str(file_path))
        num_pages = len(reader.pages)

        for idx, page in enumerate(reader.pages):
            page_num = idx + 1
            raw_text = page.extract_text() or ""
            cleaned = clean_extracted_text(raw_text)
            char_count = len(cleaned)

            is_empty = char_count < 15
            if is_empty:
                empty_pages += 1

            pages_data.append({
                "page_number": page_num,
                "text": cleaned,
                "char_count": char_count,
                "is_empty": is_empty,
            })
            total_chars += char_count

        stats = {
            "total_pages": num_pages,
            "total_chars": total_chars,
            "empty_pages_count": empty_pages,
            "has_scanned_pages": empty_pages > 0 and (empty_pages / max(1, num_pages) > 0.5),
        }

        return True, "Extraction successful", pages_data, stats
    except Exception as e:
        return False, f"Extraction failed: {str(e)}", [], {}


def save_extracted_text(
    file_path: Path,
    output_dir: Path,
    doc_metadata: Dict[str, Any],
    pages_data: List[Dict[str, Any]],
    stats: Dict[str, Any],
    output_filename: str = "",
) -> Path:
    """
    Saves extracted pages and metadata as JSON in output_dir.
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    out_file = output_dir / (output_filename or f"{file_path.stem}.json")

    data = {
        "doc_id": doc_metadata.get("doc_id", file_path.stem),
        "filename": file_path.name,
        "title": doc_metadata.get("title", file_path.stem.replace("_", " ").title()),
        "category": doc_metadata.get("category", "other"),
        "publisher": doc_metadata.get("publisher", "Official Publication"),
        "url": doc_metadata.get("url", ""),
        "source_sha256": doc_metadata.get("sha256", ""),
        "stats": stats,
        "pages": pages_data,
    }

    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    return out_file

