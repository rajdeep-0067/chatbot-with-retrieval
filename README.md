# Full-Stack Retrieval-Augmented Generation (RAG) Chatbot

A production-ready, full-stack Retrieval-Augmented Generation (RAG) chatbot that allows users to upload documents (PDF, DOCX, TXT, CSV, MD) and chat with them in real-time. It retrieves the most relevant semantic context chunks and streams answers using an OpenAI-compatible LLM with inline citations, search confidence indicators, and conversation memory.

---

## Features

- **Multi-Format Document Extraction**: Extracts and structures text from **PDF, DOCX, TXT, CSV, and Markdown** files.
- **Asynchronous Vector Database**: Utilizes `FAISS` for low-latency similarity search. Fallbacks gracefully to a custom NumPy cosine-similarity search if native FAISS is unavailable.
- **Incremental Indexing**: Dynamically indexes newly uploaded documents and cleans up database vectors on document deletion.
- **Chat Interface**: A ChatGPT-style React UI with a light/dark mode theme system, clean scrollbars, and fluid animations.
- **Citations & Sources**: Highlights source references below every response (with document name, page, and match score) and enables previewing source text chunks in modal tooltips.
- **Match Confidence Score**: Displays a similarity matching confidence bar for every response.
- **SSE Streaming**: Connects to an OpenAI-compatible LLM endpoint and streams responses token-by-token.
- **Flexible Configuration**: Full environment variable customization for LLM endpoints, embedding models, vector database choices, and chunking strategies.

---

## Project Structure

```
├── backend/
│   ├── app.py                     # FastAPI application entrypoint
│   ├── config.py                  # Configurations loaded via Pydantic Settings
│   ├── Dockerfile                 # Container setup for backend
│   ├── requirements.txt           # Python dependencies
│   ├── routes/
│   │   ├── chat_routes.py         # SSE Chat stream route
│   │   └── document_routes.py     # Document REST endpoints (upload, list, process, delete)
│   ├── services/
│   │   ├── document_service.py    # Parsers (pdf, docx, csv, txt) & text-splitter
│   │   └── rag_service.py         # Embeddings generator & prompt formulator
│   └── vectorstore/
│       └── vector_store.py        # FAISS wrapper with numpy cosine fallback
├── frontend/
│   ├── src/
│   │   ├── App.jsx                # Main react dashboard orchestrator
│   │   ├── index.css              # Custom styling system and variable theme tokens
│   │   ├── main.jsx               # React DOM entry
│   │   ├── components/
│   │   │   ├── ChatInterface.jsx  # Chat bubbles, input box, and sources list
│   │   │   └── DocumentUpload.jsx # File drop zone, index status, and delete options
│   │   └── services/
│   │       └── api.js             # API client & async SSE reader
│   ├── Dockerfile                 # Multi-stage production build (Node + Nginx)
│   └── package.json               # Frontend dependencies (React + Vite)
├── sample_documents/              # Sample files for testing
├── uploads/                       # Uploaded document files
├── data/                          # Vector store indexes
├── .env                           # Environment configuration
└── docker-compose.yml             # Orchestrates multi-container setup
```

---

## Configuration

All configuration is managed through a `.env` file in the project root:

| Variable | Description | Default |
|---|---|---|
| `LLM_API_KEY` | API Key for your LLM provider | `mock-key` |
| `LLM_API_BASE` | Base URL for OpenAI-compatible endpoint | `https://api.openai.com/v1` |
| `LLM_MODEL` | LLM model identifier | `gpt-4o-mini` |
| `EMBEDDING_MODEL`| SentenceTransformer embedding model | `all-MiniLM-L6-v2` |
| `VECTOR_DB` | Chosen vector database | `faiss` |
| `CHUNK_SIZE` | Target size for text chunks (characters) | `800` |
| `CHUNK_OVERLAP` | Character overlap between adjacent chunks | `150` |
| `RETRIEVAL_TOP_K`| Number of chunks to retrieve per query | `4` |
| `HOST` | FastAPI server binding host | `0.0.0.0` |
| `PORT` | FastAPI server port | `8000` |

---

## Setup & Running Locally

### Prerequisites
1. **Python 3.13+**
2. **Node.js 20+ & NPM**

### Step 1: Run the Backend
1. Open a terminal inside the project root directory.
2. Initialize virtual environment:
   ```bash
   python -m venv backend/.venv
   ```
3. Activate the virtual environment:
   - **Windows PowerShell**: `backend\.venv\Scripts\Activate.ps1`
   - **macOS/Linux**: `source backend/.venv/bin/activate`
4. Install python requirements:
   ```bash
   pip install -r backend/requirements.txt
   ```
5. Run the FastAPI development server:
   ```bash
   python -m backend.app
   ```
   The backend API docs will be available at `http://localhost:8000/docs`.

### Step 2: Run the Frontend
1. Open a new terminal inside the `frontend/` directory.
2. Install npm dependencies:
   ```bash
   npm install
   ```
3. Run the Vite development server:
   ```bash
   npm run dev
   ```
   The React application will be available at `http://localhost:5173`.

---

## Running with Docker Compose

You can deploy the full application with a single command using Docker Compose:

```bash
docker-compose up --build
```

- **Frontend**: Accessible at `http://localhost` (port 80).
- **Backend API**: Accessible at `http://localhost:8000`.

---

## Testing with Sample Documents

The project comes pre-populated with sample files inside `sample_documents/` and the initialized `uploads/` folder:
1. `company_policy.txt` - ACME Corp holiday, sick leave, and PTO rules.
2. `product_specs.md` - Router 3000 hardware/wireless specs.
3. `financial_data.csv` - Quarterly revenues, expenses, and growth statistics.

**Example queries to try after indexing:**
- "How many days of PTO can I roll over at ACME Corp?"
- "What are the hardware and RAM specifications for the Router 3000 Pro?"
- "What was the net profit and growth rate in Q4 2025?"
- "What happens if a holiday falls on a Sunday?"
- "What is the capital of France?" (Should return: *"I couldn't find this information in the uploaded documents."*)
