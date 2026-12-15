from pathlib import Path
from utils.source_validator import is_valid_pdf_magic_bytes

def test_rejects_non_pdf(tmp_path: Path):
    file = tmp_path / "not.pdf"
    file.write_bytes(b"not a pdf")
    assert is_valid_pdf_magic_bytes(file) is False
