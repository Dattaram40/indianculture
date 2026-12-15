"""
CLI Script: Collect Indian Cultural PDFs from Official Online Repositories.
Usage:
    python scripts/collect_pdfs.py
"""

import sys
from pathlib import Path

# Add project root to sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from web_collector import WebPDFCollector
import config


def main():
    print("=" * 60)
    print(" IndianCulture AI: Autonomous PDF Research and Collection")
    print("=" * 60)

    collector = WebPDFCollector(
        documents_dir=config.DOCUMENTS_DIR,
        manifest_path=config.DOCUMENT_MANIFEST_PATH,
        report_path=config.COLLECTION_REPORT_PATH,
    )

    _, summary = collector.run_collection()

    print("\n" + "=" * 60)
    print(" Collection Summary")
    print("=" * 60)
    print(f"Total Documents Target:    {summary['total_documents']}")
    print(f"Successfully Collected:    {summary['successful_downloads']}")
    print(f"Failed Downloads:          {summary['failed_downloads']}")
    print(f"Duplicate Files:           {summary['duplicate_files']}")
    print("\nCategory Distribution:")
    for cat, count in summary["category_counts"].items():
        print(f"  - {cat.replace('_', ' ').title():20}: {count} PDFs")
    print("=" * 60)
    print(f"Manifest written to: {config.DOCUMENT_MANIFEST_PATH}")
    print(f"Report written to:   {config.COLLECTION_REPORT_PATH}")


if __name__ == "__main__":
    main()

