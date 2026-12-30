# DevDocs AI — Code Documentation Assistant

A local Flask dashboard for asking programming questions about your own PDF, TXT, and
DOCX documentation. It combines LangChain, Groq, Sentence Transformers, and ChromaDB
for retrieval-augmented answers, and SQLite for document metadata and chat history.
It also includes separate Python code explanation and traceback debugging tools.

**Local app:** <http://127.0.0.1:5000/> (available only while the app is running on your computer)

**Live demo:** <https://rag-llm-code-documentation-assistant.onrender.com>

## Deploy a public demo on Render

1. Start from [Render's deploy flow](https://render.com/deploy?repo=https%3A%2F%2Fgithub.com%2Fshaikkhadeerahamad%2FRAG-LLM-Code-documentation-assistant-)
   or choose **New +** > **Blueprint** in the [Render dashboard](https://dashboard.render.com/)
   and connect this GitHub repository.
2. Render reads `render.yaml` and asks for `GROQ_API_KEY`. Enter the key as a
   Render secret; do not commit it to this repository. Render generates `SECRET_KEY`.
3. After the deploy succeeds, open the `onrender.com` URL shown for the service.
   That service URL is the public live demo link.

This demo has no login: anyone with its URL can use the shared app, including its
Groq API key quota, uploaded documents, and conversations. Do not upload private
documents. The free service has ephemeral storage, so uploaded files, vector data,
and conversations can be lost when the service restarts or redeploys. Its resources
may also be insufficient to load the local embedding model; use a larger plan if
embedding or document uploads fail.

## Features

- Upload, browse, deduplicate, and remove PDF, TXT, and DOCX documentation.
- Split and embed documents locally, then retrieve relevant passages with ChromaDB.
- Ask questions using Groq; answers receive retrieved excerpts and display source files
  and page references. If no relevant material is retrieved, the assistant is instructed
  to say so rather than attribute unsupported claims to a document.
- Reopen and delete saved conversations.
- Get beginner-friendly Python code walkthroughs and error/traceback explanations.
- Responsive dark dashboard; documents, vector data, and chat records are stored locally.

## Requirements

- Python 3.10 or newer (Python 3.11 or 3.12 is recommended for broad ML-package support).
- A Groq API key from [Groq Console](https://console.groq.com/keys) for AI
  responses. The embedding model downloads from Hugging Face on the first document
  upload or question and runs locally.
- Internet access for the first dependency/model downloads and the frontend CDN assets.

## Install and run

Open PowerShell in the project directory:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `.env` and set `GROQ_API_KEY` to your Groq key and a private,
random `SECRET_KEY`. Never commit `.env`. Then start the application:

```powershell
python app.py
```

The app binds to `127.0.0.1:5000` and attempts to open the dashboard in your browser.
Visit <http://127.0.0.1:5000> if the browser does not open automatically. The first
document indexing operation downloads the configured embedding model and may take a
few minutes.

## Configuration

| Variable | Default | Purpose |
| --- | --- | --- |
| `GROQ_API_KEY` | (required for AI) | Private Groq API key from Groq Console |
| `SECRET_KEY` | random per process | Flask secret; set a persistent random value outside local development |
| `GROQ_MODEL` | `openai/gpt-oss-120b` | Chat model available on Groq |
| `EMBEDDING_MODEL` | `sentence-transformers/all-MiniLM-L6-v2` | Local sentence-transformer model |
| `MAX_UPLOAD_SIZE` | `16777216` | Maximum upload size in bytes (16 MiB) |
| `CHUNK_SIZE` | `1000` | Document chunk size in characters |
| `CHUNK_OVERLAP` | `150` | Overlap between document chunks |
| `RETRIEVAL_K` | `5` | Number of relevant passages requested |

The SQLite database is `database/app.db`; uploaded originals are in `uploads/`; the
persistent Chroma collection and embedding data are in `vectorstore/`. These runtime
directories are ignored by Git.

## Try it

1. Open **Add documentation** and upload `sample_docs/python_flask_guide.txt`.
2. Ask “How do Flask routes work?” and inspect the source chips beneath the answer.
3. Open **Code explainer** and paste a Python function.
4. Open **Error debugger** and paste an error or traceback, optionally with its code.
5. Use the sidebar to reopen or remove conversations and manage uploaded sources.

Scanned/image-only PDFs are not OCR-processed and will be rejected if no text can be
extracted. Convert them to searchable PDFs before upload.

## Tests

Run the focused test suite from the project directory:

```powershell
python -m unittest discover -s tests -v
```

Tests exercise SQLite persistence and conversation/document lifecycle without making
external LLM or embedding calls. For an end-to-end check, configure `.env`, start the
app, upload the sample guide, and ask a question based on its Flask route section.

## Deployment notes

This starter is intentionally designed for a single trusted local user, not an
internet-facing multi-user service. Before deploying publicly, add authentication,
CSRF protection, per-user data isolation, HTTPS, request rate limits, and managed
secret storage. Set a strong `SECRET_KEY`, provision persistent storage for `database`,
`uploads`, and `vectorstore`, and configure the host to bind only as appropriate for
your secured deployment. Never expose the Groq key in client-side code.

## Project layout

```text
app.py
config.py
database/
  db_manager.py
services/
  code_explainer.py
  document_loader.py
  document_service.py
  embedding_service.py
  error_analyzer.py
  llm.py
  rag_pipeline.py
  text_splitter.py
  vector_store.py
static/
  css/style.css
  js/script.js
templates/index.html
sample_docs/python_flask_guide.txt
tests/
```
