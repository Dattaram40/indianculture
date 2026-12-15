"""
Source Validator Utility for IndianCulture AI.
Validates downloaded and uploaded PDF documents, checks integrity,
detects duplicate files using SHA-256 hashes, and checks URL validity.
"""

import hashlib
from pathlib import Path
from typing import Dict, Any, Tuple
import pypdf


def compute_file_hash(file_path: Path) -> str:
    """Computes SHA-256 hash of a file for duplicate detection."""
    sha256 = hashlib.sha256()
    with open(file_path, "rb") as f:
        while chunk := f.read(65536):
            sha256.update(chunk)
    return sha256.hexdigest()


def is_valid_pdf_magic_bytes(file_path: Path) -> bool:
    """Verifies that the file begins with the PDF magic header %PDF-."""
    try:
        with open(file_path, "rb") as f:
            header = f.read(5)
            return header.startswith(b"%PDF-")
    except Exception:
        return False


def validate_pdf_file(file_path: Path) -> Tuple[bool, str, Dict[str, Any]]:
    """
    Validates a PDF file:
    1. Exists and is not empty (> 1 KB).
    2. Has valid PDF magic bytes.
    3. Can be opened and parsed by pypdf.
    4. Has at least 1 page.
    
    Returns:
        (is_valid, error_message, metadata_dict)
    """
    path = Path(file_path)
    if not path.exists():
        return False, f"File does not exist: {path}", {}

    file_size = path.stat().st_size
    if file_size < 1024:
        return False, f"File too small ({file_size} bytes), likely corrupted or empty.", {}

    if not is_valid_pdf_magic_bytes(path):
        return False, "File does not start with valid PDF magic bytes (%PDF-).", {}

    try:
        reader = pypdf.PdfReader(str(path))
        num_pages = len(reader.pages)
        if num_pages == 0:
            return False, "PDF contains 0 pages.", {}

        # Try to read the text of the first page to confirm readable stream
        _ = reader.pages[0].extract_text() or ""

        metadata = {
            "file_size": file_size,
            "num_pages": num_pages,
            "sha256": compute_file_hash(path),
            "filename": path.name,
        }
        return True, "Valid PDF", metadata
    except Exception as e:
        return False, f"Failed to parse PDF: {str(e)}", {}


def validate_url(url: str) -> bool:
    """Checks if a URL has a valid HTTP/HTTPS scheme and formatting."""
    if not url or not isinstance(url, str):
        return False
    url = url.strip()
    return url.startswith("http://") or url.startswith("https://")

