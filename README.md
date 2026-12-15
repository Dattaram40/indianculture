# IndianCulture AI

A local Retrieval-Augmented Generation (RAG) application. It extracts text from cultural heritage PDFs, splits it into page-aware chunks, creates Sentence Transformers embeddings, stores them in FAISS, retrieves relevant passages, and asks Google Gemini to formulate an answer grounded in those passages.

## Included starter knowledge source

`data/documents/history/NIOS_Indian_Culture_and_Heritage.pdf` — the NIOS Indian Culture and Heritage PDF supplied with this project. It is included as a source document; the vector index is generated locally on the first build.

## Requirements

- Windows 10/11
- Python 3.10 or newer (the project has been set up with Python 3.13)
- Internet access for first-time Python package/model downloads and Gemini requests
- A Google AI Studio API key for generated answers

## Production hosting

This is a Streamlit application that loads a local Sentence Transformers model and a FAISS index; it is not a Next.js app. Host it as a long-running Python service/container with durable storage for indexed PDFs and user uploads. Build the initial index during image creation or on persistent storage, and inject `GEMINI_API_KEY` through the host's secret manager. Do not deploy it as a Next.js project on Vercel without first redesigning the indexing and storage architecture for serverless execution.

## Run in VS Code (Windows PowerShell)

Open the `IndianCulture-AI` folder in VS Code. In the integrated PowerShell terminal, verify Python and create the environment:

```powershell
py --list
py -3.13 --version
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python --version
python -m pip install --upgrade pip
python -m pip install -r .\requirements.txt
```

If PowerShell blocks the activation script, allow it only for the current terminal session and activate again:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

If `python` opens the Microsoft Store or is not found, install 64-bit Python from [python.org](https://www.python.org/downloads/windows/), enable the Python launcher/PATH options, and disable the `python.exe`/`python3.exe` App execution aliases under **Windows Settings → Apps → Advanced app settings → App execution aliases**. Open a new terminal and verify `py --list` before creating the environment.

Create your local API configuration:

```powershell
Copy-Item .env.example .env
notepad .env
```

Paste your own Google AI Studio key after `GEMINI_API_KEY=` and save. Do not share `.env` or commit it to Git. The default `GEMINI_MODEL` is `gemini-3.5-flash-lite`, listed as stable in [Google's Gemini API model documentation](https://ai.google.dev/gemini-api/docs/models/gemini-3.5-flash-lite). Model access can still vary by API key/project; use **Test Gemini connection** in the sidebar to verify the configured model with a real API request. If it is unavailable to your key, set `GEMINI_MODEL` in `.env` to a model available in Google AI Studio.

Build the knowledge base (first run downloads the embedding model and can take a few minutes):

```powershell
python scripts\build_knowledge_base.py --rebuild
```

Start the application:

```powershell
streamlit run app.py
```

Streamlit will print a local address, normally `http://localhost:8501`.

## Useful maintenance commands

Rebuild the index from every PDF in `data/documents/` after adding/replacing documents:

```powershell
python scripts\build_knowledge_base.py --rebuild
```

Extract and report PDF text without rebuilding the index:

```powershell
python scripts\process_documents.py --force
```

Run the automated tests:

```powershell
python -m pytest -q
```

The initial build extracts the included 331-page NIOS PDF, downloads the configured Sentence Transformer model if needed, and writes `data\faiss_index\index.faiss` plus its metadata. Later builds reuse cached extraction and skip documents whose content hash is already indexed. Use `--rebuild` only after changing chunking/embedding settings or when you want to recreate the complete index.

## Add more documents

Put PDF files under the matching category folder in `data/documents/`:

- `history/`
- `festivals/`
- `religions/`
- `monuments/`
- `art_and_culture/`
- `languages/`
- `dance_and_music/`
- `regional_culture/`
- `other/`

Then rebuild the index. Scanned/image-only PDFs may need OCR; this project currently uses text extraction with `pypdf`, not OCR.

## Troubleshooting

- **Gemini 404 / model not found:** use **Test Gemini connection** and confirm the model is enabled for your API key in Google AI Studio; update `GEMINI_MODEL` in `.env` if needed.
- **Gemini 429 / quota:** check the Google AI Studio project, billing, and model-specific rate limits.
- **Invalid API key:** confirm `GEMINI_API_KEY` in `.env`; the key is never printed by the application.
- **No FAISS index:** run the build command above; the index files are created under `data/faiss_index/`.
- **Index/metadata mismatch:** run `python .\scripts\build_knowledge_base.py --rebuild` to recreate both files.
- **PDF has no extracted text:** it may be scanned. Use an OCR-processed/searchable PDF.
- **First run is slow:** Sentence Transformers downloads its model on first use and caches it locally.
- **Python install errors:** verify `py --list`, ensure the intended interpreter is selected, then recreate the virtual environment with that interpreter.

## Project structure

```text
IndianCulture-AI/
├── app.py
├── config.py
├── rag.py
├── embeddings.py
├── vector_store.py
├── document_loader.py
├── utils/
├── scripts/
├── tests/
└── data/
    ├── documents/history/NIOS_Indian_Culture_and_Heritage.pdf
    ├── extracted_text/
    └── faiss_index/
```

## Important note

This application retrieves relevant passages from the included PDF and sends those passages with the question to Gemini. The PDF is not used to fine-tune Gemini. Answers and citations should always be checked against the cited source pages, especially for contested or interpretive historical topics.
