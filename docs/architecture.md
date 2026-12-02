# Architecture reference

This project follows the service separation in Vinta Software's open-source
[Next.js FastAPI template](https://github.com/vintasoftware/nextjs-fastapi-template),
reviewed on December 1, 2026. It is an architectural reference, not a cloned fork;
the scaffold's application code is written for this converter.

| Reference layout | This project | Responsibility |
|---|---|---|
| `nextjs-frontend/` | `frontend/` | Next.js App Router and TypeScript UI |
| `fastapi_backend/app/main.py` | `backend/app/main.py` | FastAPI application and router registration |
| `fastapi_backend/app/routes/` | `backend/app/routes/` | HTTP endpoints |
| `fastapi_backend/app/config.py` | `backend/app/config.py` | Validated environment settings |
| `docker-compose.yml` | `compose.yaml` | Separate frontend/backend services |

Reference files inspected:

- [Application entry point](https://github.com/vintasoftware/nextjs-fastapi-template/blob/main/fastapi_backend/app/main.py)
- [Settings](https://github.com/vintasoftware/nextjs-fastapi-template/blob/main/fastapi_backend/app/config.py)
- [Example router](https://github.com/vintasoftware/nextjs-fastapi-template/blob/main/fastapi_backend/app/routes/items.py)
- [Compose services](https://github.com/vintasoftware/nextjs-fastapi-template/blob/main/docker-compose.yml)
- [Upstream MIT license](https://github.com/vintasoftware/nextjs-fastapi-template/blob/main/LICENSE.txt)

## Scope of the adaptation

Keep the `frontend/` and `backend/` names from our project plan. The template's
authentication, database, email service and generated API client are unnecessary
for the current foundation and are omitted. Do not create empty models, services,
or repositories until actual conversion behavior requires them.

Next.js forwards `/api/v1/*` requests to FastAPI through a rewrite. The browser
uses relative URLs; `API_BASE_URL` is a server-side build/runtime setting, not a
public browser variable. This establishes local service communication. A public
upload deployment should use the dedicated reverse proxy, body limits and
conversion isolation described in `PROJECT_PLAN.md`.

FastAPI serves `GET /api/v1/health` and `POST /api/v1/convert`. The conversion route
bounds uploads and supervises a temporary parser process. See the
[conversion decision](conversion-decision.md) for parser rationale and limitations.
