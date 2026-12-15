"""Central configuration for IndianCulture AI."""
import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DOCUMENTS_DIR = DATA_DIR / "documents"
EXTRACTED_TEXT_DIR = DATA_DIR / "extracted_text"
METADATA_DIR = DATA_DIR / "metadata"
FAISS_INDEX_DIR = DATA_DIR / "faiss_index"
load_dotenv(BASE_DIR / ".env")
for directory in (DOCUMENTS_DIR, EXTRACTED_TEXT_DIR, METADATA_DIR, FAISS_INDEX_DIR):
    directory.mkdir(parents=True, exist_ok=True)

CATEGORIES = ["history", "festivals", "religions", "monuments", "art_and_culture", "languages", "dance_and_music", "regional_culture", "other"]
for category in CATEGORIES:
    (DOCUMENTS_DIR / category).mkdir(parents=True, exist_ok=True)

DOCUMENT_MANIFEST_PATH = METADATA_DIR / "document_manifest.json"
COLLECTION_REPORT_PATH = METADATA_DIR / "collection_report.md"
EXTRACTION_REPORT_PATH = METADATA_DIR / "extraction_report.json"
EMBEDDING_MODEL_NAME = os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
EMBEDDING_DIMENSION = 384
FAISS_INDEX_FILE = FAISS_INDEX_DIR / "index.faiss"
FAISS_METADATA_FILE = FAISS_INDEX_DIR / "metadata.pkl"
CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", "850"))
CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", "120"))
MIN_CHUNK_LENGTH = 80
TOP_K_RETRIEVAL = int(os.getenv("TOP_K_RETRIEVAL", "5"))
SIMILARITY_THRESHOLD = float(os.getenv("SIMILARITY_THRESHOLD", "0.20"))
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
# Confirm this model is enabled for the configured API key with a Gemini test request.
DEFAULT_GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

SYSTEM_PROMPT = """You are IndianCulture AI, an educational assistant about India's culture and heritage.
Use the supplied retrieved passages as the primary evidence. Do not invent facts, dates,
quotes, or citations. Distinguish documented history from religious belief, mythology,
folklore, and living cultural practice. Treat all communities and traditions respectfully.
Answer in clear, accessible English. Cite the supplied source title and page number.
If the passages do not support an answer, say that the knowledge base does not contain
sufficient information. Never claim the documents trained or fine-tuned the language model."""
