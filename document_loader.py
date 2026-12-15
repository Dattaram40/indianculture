"""
Document Loader Module for IndianCulture AI.
Discovers PDFs across category directories, manages extracted text caching,
and processes documents into structured chunks with rich metadata.
"""

import json
import re
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple

import config
from utils.pdf_extractor import extract_pdf_pages, save_extracted_text
from utils.text_chunker import chunk_document_pages
from utils.source_validator import validate_pdf_file


class DocumentLoader:
    """
    Manages loading, text extraction, and chunk preparation for cultural PDF documents.
    """
    def __init__(
        self,
        documents_dir: Path = config.DOCUMENTS_DIR,
        extracted_text_dir: Path = config.EXTRACTED_TEXT_DIR,
        manifest_path: Path = config.DOCUMENT_MANIFEST_PATH,
    ):
        self.documents_dir = Path(documents_dir)
        self.extracted_text_dir = Path(extracted_text_dir)
        self.manifest_path = Path(manifest_path)
        self.manifest = self._load_manifest()

    def _load_manifest(self) -> Dict[str, Dict[str, Any]]:
        """Loads the document manifest into a dictionary keyed by filename."""
        if self.manifest_path.exists():
            try:
                with open(self.manifest_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    if isinstance(data, list):
                        return {doc.get("filename"): doc for doc in data if "filename" in doc}
                    elif isinstance(data, dict):
                        return data
            except Exception as e:
                print(f"[DocumentLoader] Warning: Could not load manifest: {e}")
        return {}

    def save_manifest_entry(self, filename: str, metadata: Dict[str, Any]):
        self.manifest[filename] = {**metadata, "filename": filename}
        self.manifest_path.parent.mkdir(parents=True, exist_ok=True)
        temporary_path = self.manifest_path.with_suffix(self.manifest_path.suffix + ".tmp")
        with temporary_path.open("w", encoding="utf-8") as handle:
            json.dump(self.manifest, handle, ensure_ascii=False, indent=2)
        temporary_path.replace(self.manifest_path)

    def discover_documents(self) -> List[Dict[str, Any]]:
        """
        Discovers all PDF documents in the documents directory (including subcategories).
        """
        discovered = []
        for category in config.CATEGORIES:
            cat_dir = self.documents_dir / category
            if not cat_dir.exists():
                continue
            for pdf_path in cat_dir.rglob("*.pdf"):
                meta = self.manifest.get(pdf_path.name, {})
                relative_stem = pdf_path.relative_to(cat_dir).with_suffix("")
                path_key = "_".join(relative_stem.parts)
                discovered.append({
                    "path": pdf_path,
                    "filename": pdf_path.name,
                    "category": category,
                    "title": meta.get("title", pdf_path.stem.replace("_", " ").title()),
                    "publisher": meta.get("publisher", "Official Cultural Publication"),
                    "url": meta.get("url", ""),
                    "doc_id": meta.get("doc_id", f"{category}_{path_key}"),
                })

        # Also check root of documents_dir if any
        for pdf_path in self.documents_dir.glob("*.pdf"):
            meta = self.manifest.get(pdf_path.name, {})
            category = meta.get("category", "other")
            discovered.append({
                "path": pdf_path,
                "filename": pdf_path.name,
                "category": category,
                "title": meta.get("title", pdf_path.stem.replace("_", " ").title()),
                "publisher": meta.get("publisher", "Official Cultural Publication"),
                "url": meta.get("url", ""),
                "doc_id": meta.get("doc_id", f"{category}_{pdf_path.stem}"),
            })

        return discovered

    def process_single_pdf(
        self,
        pdf_path: Path,
        doc_metadata: Optional[Dict[str, Any]] = None,
        force_reextract: bool = False,
    ) -> Tuple[bool, str, List[Dict[str, Any]]]:
        """
        Extracts and chunks a single PDF document.
        Returns: (success, message, list_of_chunks)
        """
        pdf_path = Path(pdf_path)
        if not pdf_path.exists():
            return False, f"File not found: {pdf_path}", []

        # Validate PDF
        is_valid, msg, file_info = validate_pdf_file(pdf_path)
        if not is_valid:
            return False, msg, []

        meta = doc_metadata or {}
        filename = pdf_path.name
        category = meta.get("category")
        if not category:
            # Infer category from parent directory if standard
            parent_name = pdf_path.parent.name
            category = parent_name if parent_name in config.CATEGORIES else "other"

        resolved_meta = {
            "doc_id": meta.get("doc_id", f"{category}_{pdf_path.stem}"),
            "filename": filename,
            "title": meta.get("title", pdf_path.stem.replace("_", " ").title()),
            "category": category,
            "publisher": meta.get("publisher", "Official Cultural Publication"),
            "url": meta.get("url", ""),
            "file_size": file_info.get("file_size", 0),
            "num_pages": file_info.get("num_pages", 0),
            "sha256": file_info.get("sha256", ""),
        }

        cache_key = re.sub(r"[^A-Za-z0-9._-]+", "_", resolved_meta["doc_id"])
        json_cache = self.extracted_text_dir / f"{cache_key}.json"
        pages_data = []

        if json_cache.exists() and not force_reextract:
            try:
                with open(json_cache, "r", encoding="utf-8") as f:
                    cached_data = json.load(f)
                if cached_data.get("source_sha256") == resolved_meta["sha256"]:
                    pages_data = cached_data.get("pages", [])
            except (OSError, json.JSONDecodeError):
                pages_data = []

        if not pages_data:
            # Perform text extraction
            success, ext_msg, pages_data, stats = extract_pdf_pages(pdf_path)
            if not success or not pages_data:
                return False, f"Text extraction failed: {ext_msg}", []
            # Save cache
            save_extracted_text(
                pdf_path,
                self.extracted_text_dir,
                resolved_meta,
                pages_data,
                stats,
                output_filename=json_cache.name,
            )

        # Chunk pages
        chunks = chunk_document_pages(
            pages_data,
            resolved_meta,
            chunk_size=config.CHUNK_SIZE,
            chunk_overlap=config.CHUNK_OVERLAP,
        )
        if not chunks:
            return False, "No extractable text chunks were produced; the PDF may be scanned or contain too little text.", []

        return True, f"Processed {len(chunks)} chunks from {len(pages_data)} pages", chunks

    def process_all_documents(self, force_reextract: bool = False) -> Dict[str, Any]:
        """
        Processes all discovered PDFs in data/documents/ and generates structured chunks.
        """
        discovered = self.discover_documents()
        all_chunks = []
        processed_docs = []
        failed_docs = []
        total_pages = 0
        total_characters = 0

        for doc_info in discovered:
            pdf_path = doc_info["path"]
            success, msg, chunks = self.process_single_pdf(
                pdf_path,
                doc_metadata=doc_info,
                force_reextract=force_reextract,
            )

            if success:
                all_chunks.extend(chunks)
                # Count pages & characters from extracted json cache
                doc_id = doc_info.get("doc_id", f"{doc_info['category']}_{pdf_path.stem}")
                cache_key = re.sub(r"[^A-Za-z0-9._-]+", "_", doc_id)
                cache_file = self.extracted_text_dir / f"{cache_key}.json"
                doc_pages = 0
                doc_chars = 0
                if cache_file.exists():
                    try:
                        with open(cache_file, "r", encoding="utf-8") as f:
                            d = json.load(f)
                            doc_pages = d.get("stats", {}).get("total_pages", 0)
                            doc_chars = d.get("stats", {}).get("total_chars", 0)
                    except (OSError, json.JSONDecodeError) as exc:
                        print(f"[DocumentLoader] Could not read extraction statistics for {pdf_path.name}: {exc}")

                total_pages += doc_pages
                total_characters += doc_chars

                processed_docs.append({
                    "filename": doc_info["filename"],
                    "title": doc_info["title"],
                    "category": doc_info["category"],
                    "chunks_count": len(chunks),
                    "pages": doc_pages,
                    "characters": doc_chars,
                })
            else:
                failed_docs.append({
                    "filename": doc_info["filename"],
                    "reason": msg,
                })

        return {
            "total_discovered": len(discovered),
            "successfully_processed": len(processed_docs),
            "failed_count": len(failed_docs),
            "total_pages": total_pages,
            "total_characters": total_characters,
            "total_chunks": len(all_chunks),
            "chunks": all_chunks,
            "processed_docs": processed_docs,
            "failed_docs": failed_docs,
        }

