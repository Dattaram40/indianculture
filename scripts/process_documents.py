"""
CLI Script: Extract and Process Downloaded Cultural PDFs into Structured JSON.
Usage:
    python scripts/process_documents.py [--force]
"""

import sys
import json
from pathlib import Path

# Add project root to sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from document_loader import DocumentLoader
import config


def main():
    force_reextract = "--force" in sys.argv

    print("=" * 60)
    print(" IndianCulture AI: PDF Text Extraction and Processing")
    print(f" Mode: {'FORCE RE-EXTRACTION' if force_reextract else 'Incremental / Cached'}")
    print("=" * 60)

    loader = DocumentLoader()
    result = loader.process_all_documents(force_reextract=force_reextract)

    # Save extraction report
    report_file = config.EXTRACTION_REPORT_PATH
    with open(report_file, "w", encoding="utf-8") as f:
        json.dump({
            "total_discovered": result["total_discovered"],
            "successfully_processed": result["successfully_processed"],
            "failed_count": result["failed_count"],
            "total_pages": result["total_pages"],
            "total_characters": result["total_characters"],
            "total_chunks": result["total_chunks"],
            "failed_docs": result["failed_docs"],
        }, f, indent=2, ensure_ascii=False)

    print("\n" + "=" * 60)
    print(" Extraction Results")
    print("=" * 60)
    print(f"Total PDFs Discovered:        {result['total_discovered']}")
    print(f"Successfully Extracted:       {result['successfully_processed']}")
    print(f"Failed PDFs:                  {result['failed_count']}")
    print(f"Total Pages Extracted:        {result['total_pages']}")
    print(f"Total Characters Extracted:   {result['total_characters']:,}")
    print(f"Total Text Chunks Generated:  {result['total_chunks']}")
    print(f"Extraction Report Saved:      {report_file}")
    print("=" * 60)


if __name__ == "__main__":
    main()

