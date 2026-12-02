# Scaffold verification

Verified locally on December 1, 2026 using Windows, Node.js 22.18.0 and Python
3.13.7. Dependencies are recorded in the committed lockfiles.

| Check | Result |
|---|---|
| Backend Ruff lint | Passed |
| Backend Ruff formatting | Passed |
| Backend pytest | 3 passed |
| Frontend ESLint | Passed |
| Frontend type generation and TypeScript | Passed |
| Frontend production build | Passed |
| Production frontend HTTP smoke check | Passed; starter content returned |
| Direct FastAPI health request | Passed; `{"status":"ok"}` |
| Health request through Next.js rewrite | Passed; `{"status":"ok"}` |

The backend test run emitted an upstream Starlette warning about future migration
from HTTPX to HTTPX2 for TestClient. The current locked combination passed.

Docker is not installed on this machine, so container builds and Compose execution
were not verified. Linux CI is configured but has not run remotely. No visual
browser review or PDF conversion benchmark was performed during initialization.
