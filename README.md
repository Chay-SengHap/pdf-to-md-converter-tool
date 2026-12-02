# PDF to Markdown

A Next.js + FastAPI web tool for converting selectable-text PDFs to Markdown.

Upload one PDF up to 10 MiB and 50 pages. Preview the converted Markdown, edit
its source, copy it, or download a UTF-8 `.md` file. Copy and download include your
edits. Unexported edits are protected before replacement or reconversion; results
are held only in the browser tab and disappear on reload. Blank and image-only pages
are reported. Images are omitted and scanned documents require OCR before upload.

Architecture follows the service separation in
[Vinta Software's Next.js FastAPI template](https://github.com/vintasoftware/nextjs-fastapi-template).
See [the reference mapping](docs/architecture.md) and the
[project plan and ordered tasks](PROJECT_PLAN.md).

## Structure

```text
frontend/                 Next.js App Router, TypeScript, CSS modules
  src/app/                Converter page, layout and Tailwind theme
  src/components/         File upload and result interface
backend/
  app/main.py             FastAPI entry point and middleware
  app/config.py           Pydantic environment settings
  app/routes/health.py    GET /api/v1/health
  app/routes/convert.py   POST /api/v1/convert
  app/convert_worker.py   PDF extraction and Markdown formatting
  tests/                  Conversion, validation, timeout and health tests
  pyproject.toml          Python package and tool configuration
  requirements.lock       Pinned development/runtime dependencies
docs/architecture.md      Upstream reference and adaptation decisions
compose.yaml              Local frontend/backend integration
.github/workflows/ci.yml  Backend checks and frontend build
PROJECT_PLAN.md           Scope, implementation backlog and release gates
```

## Run locally on Windows / PowerShell

Prerequisites: Node.js 22.18+ in the 22 LTS line, npm, and Python 3.13.
The package also allows Python 3.12+, but the initial environment uses 3.13.

Backend, from the repository root:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.lock
.\.venv\Scripts\python.exe -m pip install --no-deps -e .
Copy-Item .env.example .env
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

In a second terminal, from the repository root:

```powershell
cd frontend
npm ci
Copy-Item .env.example .env.local
npm run dev
```

On macOS/Linux use `.venv/bin/python` and `cp` instead of the PowerShell
executable paths and `Copy-Item`. Configuration files are optional for unchanged
local defaults. Preserve existing environment files if they contain settings you
want to keep.

- Frontend: <http://localhost:3000>
- Backend health: <http://127.0.0.1:8000/api/v1/health>
- Health through the frontend proxy: <http://localhost:3000/api/v1/health>
- Interactive API docs: <http://127.0.0.1:8000/docs>

The proxied health endpoint returns `{"status":"ok"}` when both services run.
Browser API requests use relative `/api/v1/...` paths. `API_BASE_URL` is a Next.js
server setting evaluated for rewrites; rebuild after changing it in production.
Direct cross-origin development requests use the backend's `CORS_ORIGINS` JSON
list.

## Run with Docker

Requires Docker Engine/Desktop with Compose:

```powershell
docker compose up --build
```

The frontend waits for backend health and forwards requests to `backend:8000`.
Both published ports bind to the local machine only. These containers are for
local integration; public deployment still needs TLS, upload/rate/resource limits
and conversion isolation from the project plan.

## Checks

From `backend/`:

```powershell
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m ruff format --check .
```

From `frontend/`:

```powershell
npm run lint
npm run typecheck
npm run build
```

If Turbopack's local CSS worker fails to start on Windows, use
`npm run build -- --webpack` or `npm run dev -- --webpack`.

The optional browser regression check is `node tests/converter.browser.cjs`, run
from `frontend/` with both services running. It requires Chrome and an available
`playwright-core` installation (use `NODE_PATH` if installed in an external test
runner). It covers conversion, editing, exports, discard protection, safe preview,
and responsive layouts without adding browser tooling to the application bundle.

After intentionally changing Python dependencies, install `.[dev]` into the local
virtual environment and regenerate the lock from `backend/`:

```powershell
.\.venv\Scripts\python.exe -m pip freeze --exclude pdf-to-md-api | Set-Content -Encoding utf8 requirements.lock
```

Review platform-specific packages when regenerating on Windows; CI must verify
installation on Linux. Commit `requirements.lock` and `frontend/package-lock.json`.

## Conversion and privacy

FastAPI accepts multipart uploads at `POST /api/v1/convert`. The server permits
two conversions at a time and runs each parser in a separate process with a
30-second deadline. Files are held in request-scoped temporary storage and
removed on completion. Markdown stays in browser memory and can be downloaded locally.

The [conversion decision](docs/conversion-decision.md) describes the parser,
verified formats, and remaining release checks. Public hosting requires a TLS
reverse proxy with body, rate and request duration limits.
# pdf-to-md-converter-tool
