# Frontend

Next.js App Router with TypeScript and CSS modules. See the root README for setup
and `../docs/architecture.md` for the open-source architecture reference.

```powershell
npm ci
Copy-Item .env.example .env.local
npm run dev
```

The root page handles PDF selection, upload, Markdown preview, copy and download.
`/api/v1/*` is forwarded to FastAPI at `API_BASE_URL`. Set that variable before
building and rebuild when changing the backend destination in production.

Checks: `npm run lint`, `npm run typecheck`, `npm run build`.
