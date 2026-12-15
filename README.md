# DocChat — Local-First PDF Question Answering

<p align="center">
  <strong>Ask questions about your PDFs and get answers grounded in page-level sources.</strong>
  <br />
  A privacy-conscious document Q&A application with local document processing, semantic retrieval, and Groq/Ollama-powered answer generation.
</p>

<p align="center">
  <img src="assets/docchat-homepage.png" alt="DocChat homepage showing the PDF upload area and document workspace" width="850" />
</p>

## Overview

DocChat is a PDF question-answering assistant designed to make information inside long documents easier to find. Upload PDF files, ask questions in natural language, and inspect the source references returned with an answer.

PDF text extraction, chunking, embedding generation, and vector retrieval run locally. An LLM is used for answer synthesis through the Groq API, or through a locally running Ollama model. This design keeps document processing on your machine while allowing you to choose the answer-generation provider.

## Features

- **PDF upload:** Add PDF documents through the upload interface.
- **Multiple documents:** Keep documents in a workspace and choose which documents to search.
- **Semantic retrieval:** Find relevant passages using sentence embeddings and FAISS similarity search.
- **Page-level citations:** Inspect the document and page references associated with retrieved passages.
- **Source previews:** Review retrieved snippets to understand the evidence behind an answer.
- **Provider choice:** Use Groq or a local Ollama instance for answer generation.
- **Local-first processing:** PDF extraction, chunking, embeddings, and vector search run locally.
- **Document management:** View and delete uploaded documents.
- **Light/dark interface:** Switch the application theme.
- **Evaluation suite:** Run a repeatable question set to measure retrieval and answer quality.

## Application Screenshots

### 1. Homepage and upload workspace

The initial workspace provides a PDF upload area, document list, and question panel.

<p align="center">
  <img src="assets/docchat-homepage.png" alt="DocChat initial homepage" width="850" />
</p>

### 2. Asking questions with source references

The working interface shows uploaded documents, document selection, answers, and clickable source references with page numbers. Retrieved snippets can be inspected to validate the answer.

<p align="center">
  <img src="assets/docchat-working.png" alt="DocChat answering questions with page-level source references" width="850" />
</p>

## How It Works

1. **Upload:** A PDF is submitted to the FastAPI backend.
2. **Extract:** The backend extracts text page by page.
3. **Chunk:** Extracted text is divided into overlapping chunks while retaining page metadata.
4. **Embed:** `all-MiniLM-L6-v2` converts chunks into vector embeddings.
5. **Index:** FAISS stores the vectors for similarity search; document and chunk metadata are stored in SQLite.
6. **Retrieve:** A question is embedded and the most relevant chunks are retrieved from the selected documents.
7. **Generate:** The retrieved context is sent to the configured Groq or Ollama model to compose an answer.
8. **Cite:** Source references identify the PDF and page associated with retrieved content.

## Architecture

```text
┌──────────────────────────────┐
│       React + Vite UI        │
│                              │
│  PDF upload · Document list  │
│  Chat · Source references    │
└──────────────┬───────────────┘
               │ HTTP / JSON
               ▼
┌──────────────────────────────┐
│        FastAPI Backend       │
│                              │
│  Document ingestion          │
│  PDF text extraction         │
│  Chunking and embeddings     │
│  Question answering         │
└───────┬──────────────┬───────┘
        │              │
        ▼              ▼
┌──────────────┐  ┌──────────────────┐
│ SQLite       │  │ FAISS             │
│ Documents &  │  │ Vector index      │
│ chunk data   │  │ Semantic search   │
└──────────────┘  └─────────┬────────┘
                            │ Retrieved context
                            ▼
                 ┌────────────────────┐
                 │ LLM provider       │
                 │ Groq API or Ollama │
                 └────────────────────┘
```

## Technology Stack

| Layer | Technologies |
|---|---|
| Frontend | React 19, Vite, CSS |
| Backend | Python 3.11+, FastAPI, Uvicorn |
| PDF processing | pypdf |
| Embeddings | sentence-transformers, `all-MiniLM-L6-v2` |
| Vector search | FAISS (`faiss-cpu`) |
| Metadata storage | SQLite, SQLAlchemy |
| Configuration | Pydantic Settings |
| LLM providers | Groq API, Ollama |
| Testing | pytest, pytest-cov |
| Containerization | Docker, Docker Compose |

## Evaluation

The project README's recorded evaluation results are:

| Metric | Recorded result |
|---|---:|
| Retrieval Hit Rate (top-5) | 100% (20/20) |
| Answer Keyword Match Rate | 90% (18/20) |
| Backend unit/integration tests | 21 passed |
| Backend test coverage | 94% |

**Evaluation setup recorded:** `data/sample_pdfs/sample_guide.pdf`, 20 questions across 5 pages, `chunk_size=500`, `overlap=50`, and `k=5`.

See [`eval/report.md`](eval/report.md) for the detailed evaluation report and [`eval/run_eval.py`](eval/run_eval.py) for the evaluation script.

> These are the results recorded for the stated sample evaluation. They should not be interpreted as a guarantee of accuracy on arbitrary PDFs or questions.

## Getting Started

### Prerequisites

- Python 3.11 or later
- Node.js 18 or later and npm
- Git
- One answer-generation option:
  - A Groq API key, or
  - Ollama installed locally with a model pulled

### 1. Clone the repository

```bash
git clone https://github.com/Voza47/DocChat.git
cd DocChat
```

### 2. Install backend dependencies

From the project root:

```bash
python -m pip install -r backend/requirements.txt
```

### 3. Install frontend dependencies

```bash
cd frontend
npm install
cd ..
```

### 4. Configure environment variables

Copy the example environment file:

**Windows Command Prompt**
```bat
copy .env.example .env
```

**PowerShell**
```powershell
Copy-Item .env.example .env
```

Edit `.env` and add your Groq API key if you want to use Groq:

```env
GROQ_API_KEY=your_groq_api_key
```

Do not commit `.env` or publish API keys. Keep secrets in environment variables and ensure `.env` is listed in `.gitignore`.

If using Ollama, install and start Ollama, then pull the model configured by the application. The original project setup notes use:

```bash
ollama serve
ollama pull llama3.2
```

Check the application's configuration for the exact provider and model environment variable names supported by your current checkout.

### 5. Run the application

On Windows, from the project root:

```bat
scripts\run_local.bat
```

When the services are running, open:

- Frontend: http://localhost:5173
- Backend API documentation: http://127.0.0.1:8000/docs

## Run with Docker

Make sure Docker Desktop is running. From the project root:

```bash
docker compose up --build
```

Then check the services:

- Frontend: http://localhost:5173
- Backend health: http://localhost:8000/health

Stop the containers with:

```bash
docker compose down
```

## API Overview

The backend routes documented in the project include:

| Method | Endpoint | Purpose |
|---|---|---|
| `POST` | `/documents` | Upload and process a PDF |
| `GET` | `/documents` | List uploaded documents |
| `DELETE` | `/documents` | Document deletion route (check backend route parameters) |
| `POST` | `/ask` | Ask a question over selected documents |
| `GET` | `/health` | Health check |

For the authoritative request/response schemas, run the backend and visit http://127.0.0.1:8000/docs.

## Deployment Notes

The original project configuration includes a `render.yaml` and `backend/Dockerfile`, which can be used as a starting point for a backend deployment.

A typical split deployment is:

1. **Backend:** Deploy the backend using the included Docker configuration or the platform's Python/Docker runtime.
2. **Secrets:** Configure `GROQ_API_KEY` as a secret environment variable in the hosting provider. Never put it in frontend code.
3. **Frontend:** Deploy the `frontend/` application to a static hosting provider.
4. **API URL:** Set the frontend's `VITE_API_URL` to the deployed backend URL, if that is the variable used by the current frontend configuration.
5. **Persistence:** Verify that uploaded files, SQLite data, and FAISS indexes are stored on persistent storage. Ephemeral hosting filesystems may be reset during redeploys or restarts.

> **Deployment consideration:** The application is local-first. A public deployment changes the privacy and persistence assumptions. Review file retention, access control, storage, and API limits before accepting other users' documents.

Add your actual deployment URLs when available:

- Frontend: _Not deployed yet_
- Backend: _Not deployed yet_

## Repository Structure

The key paths referenced by the project documentation are:

```text
DocChat/
├── backend/
│   ├── app/
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
├── data/
│   └── sample_pdfs/
├── eval/
│   ├── run_eval.py
│   └── report.md
├── scripts/
│   └── run_local.bat
├── docker-compose.yml
├── render.yaml
├── .env.example
└── README.md
```

The tree above highlights documented paths. Your actual repository may contain additional files and folders.

## Privacy and Security

- PDF extraction, embedding generation, and vector retrieval are designed to run locally.
- When Groq is selected, retrieved document context is sent to the Groq API for answer generation.
- When Ollama is selected, answer generation can run through the local Ollama service.
- Do not commit API keys, `.env` files, private documents, or local database/index files.
- Before deploying publicly, add appropriate authentication, upload validation, file-size limits, rate limiting, and data-retention controls.

## Known Limitations

- Answer quality depends on PDF text extraction, chunking, retrieval quality, and the selected language model.
- Scanned PDFs may require OCR; the documented stack uses `pypdf` for text extraction.
- LLM-generated answers can be incomplete or incorrect. Check the cited source snippets and original PDF before relying on an answer.
- Free-tier API quotas and model availability are controlled by the provider.

## Contributing

Contributions, bug reports, and suggestions are welcome.

1. Fork the repository.
2. Create a feature branch: `git checkout -b feature/your-feature`.
3. Commit your changes: `git commit -m "Add your feature"`.
4. Push the branch: `git push origin feature/your-feature`.
5. Open a pull request describing the change.

## License

No license information was provided in the supplied project README. Add a `LICENSE` file and update this section before presenting the repository as open source. Without a license, normal copyright restrictions apply.

---

<p align="center">
  Built to make searching long PDFs faster, more transparent, and easier to verify.
</p>
