# AI Template Engine

**Turn your documents into cited reports and slide decks.** Upload your sources, shape an outline, and let a local or cloud LLM write each section, with a citation behind every claim. Export to Word or PowerPoint.

[![CI](https://github.com/alankrith123/ai-template-engine/actions/workflows/ci.yml/badge.svg)](https://github.com/alankrith123/ai-template-engine/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi&logoColor=white)
![Next.js](https://img.shields.io/badge/Next.js-16-000000?logo=nextdotjs&logoColor=white)
![License](https://img.shields.io/badge/license-MIT-blue)

![Workspace: sources, outline and the generated report](docs/screenshots/workspace.png)

## What it does

1. **Upload sources.** PDF, Word, PowerPoint, Excel, CSV, text and Markdown (plus images and audio/video with optional extras). Files are processed in the background, split into passages and indexed for semantic search.
2. **Shape the outline.** Start from a template (business report, research summary, project proposal) or a blank page, edit sections by hand, or ask the AI in plain English: *"Add a Risks section after the analysis and make the background short."*
3. **Write with citations.** Each section is written only from the passages most relevant to it and streams in as the model types. Every claim is cited; click a citation to see the exact source passage.
4. **Export.** Download a Word report (superscript citations, references list with quotes) or a 16:9 slide deck (bullets per section, full text in speaker notes, reference slides), or copy the whole document as Markdown.

| Live writing | Click a citation to see its source |
|---|---|
| ![A section streaming in](docs/screenshots/streaming.png) | ![Citation popover](docs/screenshots/citation.png) |

| Search your sources | Dark mode |
|---|---|
| ![Source search](docs/screenshots/search.png) | ![Dark mode](docs/screenshots/dark.png) |

## Features

- **Projects:** each project has its own documents, search index, outline, generated text and exports, stored in SQLite, so nothing is lost on restart.
- **Retrieval:** sentence-transformer embeddings in a per-project FAISS index, overlapping chunks that keep page/slide/sheet locations, and maximal-marginal-relevance re-ranking so a section draws on varied passages.
- **Grounded writing:** the prompt lists numbered sources and the model must cite them as `[n]`. Invalid citations are dropped, and numbers are reassigned across the whole document in reading order, with the same page sharing one reference.
- **Streaming:** sections are written over Server-Sent Events. You can stop at any time, and a failed or stopped rewrite keeps the previous text.
- **Two model options:** [Ollama](https://ollama.com) runs models locally for free and privately. Setting `GEMINI_API_KEY` switches to Google Gemini (plain REST, no SDK).
- **Outline assistant:** the LLM returns a validated JSON outline. Sections it keeps retain their written text, and an accidental empty outline is refused.
- **Polished UI:** Next.js 16, React 19, Tailwind 4, light/dark/system themes, drag-and-drop uploads, live processing status, keyboard-friendly dialogs and menus, and a mobile layout with tabs.
- **Resilient:** clear messages for damaged or password-protected PDFs and unreachable models; a banner pauses writing when the model is offline; work interrupted by a restart is reset so it can be retried.

## Quick start

### With Docker (recommended)

```bash
git clone https://github.com/alankrith123/ai-template-engine.git
cd ai-template-engine
docker compose up --build
```

Open <http://localhost:3000>. The first start downloads the `gemma3` model (about 3 GB) into a volume; until then the app shows that the model is still being installed.

**Using Gemini instead of a local model:**

```bash
GEMINI_API_KEY=your-key docker compose up --build backend frontend
```

Try it with the files in [`samples/`](samples): a fictional coffee company's quarterly results, regional sales and a customer survey.

### Without Docker

Requirements: Python 3.10+, Node.js 20.9+, and either [Ollama](https://ollama.com/download) (`ollama pull gemma3`) or a [Gemini API key](https://aistudio.google.com/apikey).

```bash
./setup.sh            # Windows: setup.bat   (creates backend/.venv, installs packages)
./backend/run.sh      # Windows: backend\run.bat   -> API on http://localhost:8000
cd frontend && npm run dev                        # -> app on http://localhost:3000
```

## Configuration

Settings come from environment variables or `backend/.env` (see [`backend/.env.example`](backend/.env.example)).

| Variable | Default | Purpose |
|---|---|---|
| `LLM_PROVIDER` | `auto` | `auto` (Gemini if a key is set, else Ollama), `ollama`, `gemini`, or `fake` (offline demo model) |
| `OLLAMA_URL` / `OLLAMA_MODEL` | `http://localhost:11434` / `gemma3` | Local model server and model |
| `GEMINI_API_KEY` / `GEMINI_MODEL` | empty / `gemini-2.5-flash` | Google Gemini |
| `LLM_TIMEOUT_SECONDS` | `120` | Per-request timeout |
| `EMBEDDING_MODEL` | `all-MiniLM-L6-v2` | Sentence-transformers model for search (`hashing` = fast offline embedder for tests) |
| `STORAGE_DIR` | `storage` | Uploads, search indexes, exports and the SQLite database |
| `DATABASE_URL` | `sqlite:///storage/app.db` | Any SQLAlchemy URL |
| `MAX_UPLOAD_MB` | `50` | Largest accepted file |
| `CORS_ORIGINS` | `["http://localhost:3000"]` | Only needed if the browser calls the API directly |

The frontend proxies `/api/*` to `BACKEND_URL` (default `http://localhost:8000`).

## How it works

```mermaid
flowchart LR
    subgraph Browser
        UI[Next.js app]
    end
    subgraph Backend[FastAPI]
        API[REST + SSE API]
        ING[Ingestion<br/>PDF · DOCX · PPTX · XLSX · CSV · text]
        IDX[(FAISS index<br/>per project)]
        DB[(SQLite<br/>projects · sections · chunks)]
        GEN[Writer + citation resolver]
        EXP[DOCX / PPTX exporter]
    end
    LLM{{Ollama or Gemini}}

    UI -- "/api (proxied)" --> API
    API -- background task --> ING --> IDX
    ING --> DB
    API --> GEN
    GEN -- top passages --> IDX
    GEN -- prompt with numbered sources --> LLM
    LLM -- streamed text --> GEN -- SSE --> UI
    API --> EXP
```

**Writing a section:** the section title and focus become a search query, then the best passages are picked and re-ranked for variety. The model gets them as numbered sources and streams its answer. The `[n]` markers are resolved into footnotes that store each passage's file, location and a snippet. Export renumbers them across the document.

## API

Interactive docs are at <http://localhost:8000/docs>. The main routes:

| Method | Route | |
|---|---|---|
| `GET` `POST` | `/api/projects` | List or create projects (from a preset) |
| `GET` `PATCH` `DELETE` | `/api/projects/{id}` | Read, rename, delete |
| `POST` `PATCH` `DELETE` `PUT` | `/api/projects/{id}/sections…` | Add, edit, delete, reorder outline sections |
| `POST` | `/api/projects/{id}/outline/assist` | Edit the outline from an instruction |
| `POST` `GET` `DELETE` | `/api/projects/{id}/documents…` | Upload (background processing), list, retry, delete |
| `GET` | `/api/projects/{id}/search?q=` | Semantic search over the project's passages |
| `POST` | `/api/projects/{id}/sections/{sid}/generate` | Write a section (Server-Sent Events) |
| `POST` `GET` `DELETE` | `/api/projects/{id}/exports…` | Create DOCX/PPTX, list, download, delete |
| `GET` | `/api/llm/status` | Which model is configured and whether it's reachable |

## Development

```bash
cd backend && pytest                    # 44 tests, ~4 s, offline (fake LLM + hashing embedder)
cd frontend && npm run lint && npm run typecheck && npm run build
```

CI runs all of the above on every push and builds both Docker images.

```
backend/
  app/
    api/        FastAPI routers: projects, documents, generation (SSE), exports
    core/       ingestion, chunking, embeddings, FAISS store, retrieval, writer, outline, exporters
    llm/        Ollama, Gemini and fake providers behind one async interface
    models.py   SQLAlchemy tables      schemas.py  API models      presets.py  starter outlines
  tests/        pytest suite
frontend/
  app/          dashboard and /projects/[id] workspace
  components/   workspace panels, markdown + citation rendering, UI kit (button, dialog, menu, …)
  lib/          typed API client with SSE parser, document assembly
```

## Limitations

- Single user, with no accounts or authentication. Run it locally or behind your own auth.
- Scanned PDFs need OCR, which isn't wired up for PDFs yet. Images and audio/video need the optional extras in `backend/requirements-optional.txt`.
- Output quality depends on the model. Small local models occasionally ignore an instruction; citations are still validated against the real sources.

## Background

This started as a weekend hackathon project in September 2025 (see the first commit). It was rebuilt into this version in December 2026 with:
- persistent projects instead of one shared workspace;
- background ingestion;
- streaming generation and document-wide citations;
- a new UI;
- tests, Docker and CI.

## License

[MIT](LICENSE)
