# PDF to Markdown Converter — Project Plan and Build Tasks

Prepared: December 1, 2026  
Frontend: Next.js with TypeScript  
Backend: FastAPI with Python  
Status: Selectable-text conversion, warnings, preview, copy and download implemented.
Broader fixture evaluation and public deployment checks are pending.
See `README.md` for run instructions and `docs/architecture.md` for the open-source
reference followed during initialization.

## 1. Objective

Build a web tool that lets a user upload a PDF, convert its contents into readable Markdown, inspect the result, and download a UTF-8 `.md` file.

The first release targets PDFs containing selectable text. Conversion should preserve reading order and common document structure where possible. PDF describes visual placement rather than document semantics, so exact recovery of headings, tables, or columns cannot be guaranteed. Communicate limitations before upload and alongside the result.

### Success criteria

- A user completes upload → conversion → preview → download without creating an account.
- Downloaded Markdown matches the raw Markdown displayed in the browser.
- Invalid, oversized, encrypted, corrupt, and unsupported documents receive actionable errors.
- Scanned pages are never silently presented as successfully converted text.
- Uploaded files are temporary, isolated between requests, and removed after processing.
- Representative document fixtures meet the quality rubric in section 10.

## 2. Assumptions and release boundaries

Assume one developer, a small initial audience, and a single backend instance. Estimates assume familiarity with React and Python. The limits below are initial product decisions to validate, not measured capabilities.

| Capability | Release 1: core converter | Later milestone |
|---|---|---|
| Input | One PDF per request, up to 10 MiB and 50 pages | Larger files and batch upload |
| Text | Selectable text; Unicode preserved where extraction supports it | OCR for scanned text and language packs |
| Structure | Best-effort headings, paragraphs, lists, links, simple tables | Complex tables, columns, equations |
| Images | Omitted, with a visible limitation notice | Export images with Markdown in a ZIP |
| Output | Raw source, rendered preview, copy, `.md` download | Editor and conversion options |
| Accounts | No accounts or saved history | Add only if persistent history is requested |
| Storage | Request-scoped temporary files | Expiring object storage for asynchronous jobs |
| Processing | Bounded synchronous HTTP request with isolated conversion process | Durable queue and dedicated workers |

For a mixed PDF, return available text plus page-specific warnings for pages without extractable text. If no meaningful text can be extracted anywhere, return `OCR_REQUIRED`. A page without text may be blank or image-only; label it accurately instead of asserting that every such page is scanned. Warn that text inside images is omitted even on pages that also contain selectable text.

Explicitly excluded from release 1: AI rewriting, cloud OCR services, PDF URL import, password entry, billing, authentication, database, persistent downloads, WebSockets, and an administration dashboard.

## 3. Technology and conversion decisions

| Area | Planned choice | Reason |
|---|---|---|
| Frontend | Next.js App Router, React, TypeScript | Requested frontend stack; one page is sufficient |
| Styling | Basic CSS or scaffolded Tailwind | Use the scaffold's existing approach |
| Preview | `react-markdown` with `remark-gfm` | Render Markdown and simple tables without a custom parser |
| HTTP client | Browser `fetch`, `FormData`, `AbortController` | No client networking dependency needed |
| Backend | FastAPI, Uvicorn, Pydantic | Typed validation, upload endpoint, generated API documentation |
| Upload parsing | FastAPI `UploadFile` and `python-multipart` | Standard multipart upload support |
| PDF engine | Evaluate PyMuPDF's current Markdown API first | Reuse document extraction instead of building a layout engine |
| Process limits | Python subprocess plus container limits | Terminate expensive conversions and isolate native parser failures |
| Backend tests | pytest and HTTPX | Conversion and endpoint checks |
| Browser tests | Playwright | Verify the actual upload/download workflow |
| Packaging | Separate frontend/backend containers; local Compose | Reproducible development and deployment |

Use compatible stable releases at setup time and commit dependency locks. Select a supported Node.js LTS version satisfying Next.js requirements and a supported Python version with working parser wheels; validate both in CI. Do not freeze guessed version numbers in this plan.

### Gate A: choose the extraction engine before building the UI

1. Assemble the fixture set described in section 10.
2. Test PyMuPDF's documented Markdown API using a pinned compatible release. Current documentation directs new integrations toward the `Document` API rather than the older PyMuPDF4LLM functions. Confirm the installed version's behavior before writing the converter. [API documentation](https://pymupdf.readthedocs.io/en/latest/pymupdf4llm/api.html)
3. Record quality, runtime, peak memory, dependency footprint, and license requirements.
4. Resolve whether the project's intended distribution can satisfy the library's license. PyMuPDF's documentation describes AGPL and commercial licensing options; do not assume an unrestricted permissive license. [Licensing FAQ](https://pymupdf.readthedocs.io/en/latest/faq/index.html)
5. If that choice does not fit the project, evaluate `pdfplumber` as a text/table extraction alternative. It is not a drop-in Markdown converter: estimate the additional formatting work and repeat the quality gate before committing. [Project documentation](https://github.com/jsvine/pdfplumber)

Deliverable: a short decision record in `docs/conversion-decision.md`. Choose one engine; do not implement a plugin system or ship multiple engines in release 1. The project owner resolves intended licensing/distribution during this gate, before substantial implementation.

## 4. Architecture

```text
Browser: Next.js converter page
  | POST /api/v1/convert (multipart file)
  v
Reverse proxy: TLS, request size limit, rate limit
  |
  v
FastAPI: validation + admission limit + temporary workspace
  |
  v
Isolated conversion subprocess: parse PDF → inspect pages → Markdown
  |
  v
JSON response: Markdown + filename + page count + warnings
  |
  v
Browser: source/preview → copy or local Blob download
```

The browser calls FastAPI directly through a production same-origin `/api` proxy. Avoid forwarding the PDF through a Next.js server action. Locally, call `http://localhost:8000` with an explicit development CORS allowlist.

### Request lifecycle

1. Browser performs a convenience check on file selection and displays size/support limits.
2. Edge rejects excessive bodies before multipart parsing; allow small multipart overhead above the 10 MiB file cap.
3. Backend acquires a bounded conversion slot; excess requests receive a retryable busy response instead of an unlimited queue.
4. Backend copies the upload in chunks into a unique private temporary directory while counting bytes. Do not trust the extension or client MIME type alone.
5. An isolated child process opens the document, validates its structure and page count, checks encryption, and performs extraction with OCR explicitly disabled.
6. Parent enforces a 30-second processing deadline, terminates and reaps the child on timeout, and bounds result size to 5 MiB of UTF-8 Markdown.
7. Backend returns the result or a consistent error, removes the temporary directory, closes uploads, and releases the slot in every exit path.
8. Browser keeps the result only in memory. Clear replaces it; reload discards it. Download creates a local Blob, then revokes its object URL.

The timeout covers parsing and conversion, not just Markdown generation. Cap upload duration and total request duration separately at the proxy. A browser abort stops waiting; it does not guarantee server work stops immediately. Backend deadlines still enforce cleanup.

For the initial deployment, use one API process and at most two conversion subprocesses simultaneously. An in-memory admission limit is per process; increasing API process or replica counts requires recalculating the total resource limit. Avoid a separate database or queue until requests need durable execution beyond the HTTP deadline.

## 5. User experience

Use one responsive page with a clear title, short explanation, file picker, optional drag-and-drop, and Convert button. A native keyboard-accessible file picker is required even if drag-and-drop is provided.

### UI states

| State | Required behavior |
|---|---|
| Empty | Explain supported PDFs and limits; Convert disabled |
| Selected | Show filename and size; allow replacement or removal |
| Converting | Disable duplicate submission; show indeterminate status |
| Success | Show warnings, page count, Source/Preview tabs, Copy and Download |
| Error | Show actionable message; retain selection for a deliberate retry |

Use an indeterminate indicator: there is no real page-level progress in the synchronous API. Announce status changes accessibly, retain visible focus, label controls, and keep tables/code horizontally scrollable on small screens.

Treat converted content as untrusted. Disable raw HTML rendering, reject dangerous link protocols, disable remote image rendering, and do not fetch assets referenced by the document. External links should be clearly identified and use safe attributes. Test these choices against malicious Markdown fixtures. The renderer provides a useful baseline, but custom components and plugins can change its safety properties. [Renderer documentation](https://github.com/remarkjs/react-markdown)

## 6. API contract

### `POST /api/v1/convert`

Request: `multipart/form-data`, exactly one file field named `file`. No conversion options in release 1. FastAPI supports uploads through `UploadFile`; multipart parsing requires the upload dependency. [Upload documentation](https://fastapi.tiangolo.com/tutorial/request-files/)

Successful response: `200 application/json` with `Cache-Control: no-store`.

```json
{
  "filename": "report.md",
  "markdown": "# Report\n\nExample paragraph.\n",
  "page_count": 3,
  "warnings": [
    {
      "code": "NO_EXTRACTABLE_TEXT",
      "pages": [3],
      "message": "Page 3 contains no extractable text and may require OCR."
    }
  ]
}
```

Warning page numbers are one-based. Return an empty warnings array when none apply. Display the universal image-omission notice independently of page warnings. Derive a safe download basename from the original filename, strip path components/control characters, replace the extension with `.md`, cap its length, and fall back to `converted.md`.

Error response shape:

```json
{
  "error": {
    "code": "FILE_TOO_LARGE",
    "message": "Choose a PDF no larger than 10 MiB.",
    "request_id": "server-generated-id"
  }
}
```

| HTTP status | Error codes | User action |
|---|---|---|
| 413 | `FILE_TOO_LARGE`, `PAGE_LIMIT_EXCEEDED`, `OUTPUT_TOO_LARGE` | Use a smaller document |
| 415 | `UNSUPPORTED_FILE_TYPE` | Choose a valid PDF |
| 422 | `INVALID_UPLOAD`, `INVALID_PDF`, `ENCRYPTED_PDF`, `OCR_REQUIRED` | Correct input or use a supported document |
| 429 | `RATE_LIMITED` | Wait, then retry |
| 503 | `SERVER_BUSY` | Retry after the indicated delay |
| 504 | `CONVERSION_TIMEOUT` | Try a smaller or simpler PDF |
| 500 | `CONVERSION_FAILED` | Retry; report the request ID if persistent |

Normalize FastAPI validation errors to the same envelope. Add `Retry-After` for busy/rate-limit responses. The UI must also handle non-JSON proxy errors and network failures gracefully.

### `GET /api/v1/health`

Return `200 {"status":"ok"}` when ready to accept requests. Startup should fail if the configured converter cannot load. Health checks must not run an expensive conversion.

No download endpoint is needed: the browser already has the Markdown. Do not add server-side result storage for this release.

## 7. Suggested repository structure

```text
pdf-to-md/
  PROJECT_PLAN.md
  README.md
  .gitignore
  .env.example
  compose.yaml
  frontend/
    src/app/layout.tsx
    src/app/page.tsx
    src/app/globals.css
    src/components/converter.tsx
    src/lib/api.ts
    tests/converter.spec.ts
    package.json
    Dockerfile
  backend/
    app/main.py
    app/config.py
    app/converter.py
    app/convert_worker.py
    tests/test_converter.py
    tests/test_api.py
    tests/fixtures/
    pyproject.toml
    Dockerfile
  docs/
    conversion-decision.md
    quality-results.md
    deployment.md
```

Keep endpoint wiring and error handling in `main.py` initially; split routes only when needed. `converter.py` owns parent-side execution and cleanup; `convert_worker.py` owns parser operations. Shared API fields must stay aligned across Pydantic models, frontend types, fixtures, and integration tests.

## 8. Ordered implementation backlog

Effort is focused developer time, not a deadline. Each task includes implementation and its immediate checks. Complete dependent work in order; do not polish the UI before validating extraction quality.

| ID | Task and concrete work | Depends on | Acceptance criteria | Effort |
|---|---|---|---|---|
| T01 | Confirm release boundaries, input limits, distribution/license intent, initial supported document types | None | Decisions recorded; release 1 scope agreed | 0.5 day |
| T02 | Collect or generate non-sensitive fixtures and expected output assertions | T01 | Fixture set covers section 10; provenance documented | 0.5–1 day |
| T03 | Benchmark extraction engine; resolve Gate A; record API/version and license decision | T02 | Quality rubric passes or scope/estimate revised before proceeding | 1–2 days |
| T04 | Scaffold Next.js and FastAPI; add lockfiles, ignore rules, configuration validation and health route | T03 | Both services run locally; health and frontend smoke checks pass | 0.5–1 day |
| T05 | Implement child-process conversion: open/inspect PDF, enforce page limit, disable OCR, extract Markdown, return warnings | T04 | Happy path, Unicode, mixed-page, empty, corrupt and encrypted fixture checks pass | 1–1.5 days |
| T06 | Implement bounded uploads, private temp directories, parser deadline, process termination, output limit and admission control | T05 | Limit/timeout tests pass; files and subprocesses cleaned on success and failure | 1–1.5 days |
| T07 | Implement conversion endpoint, response models, safe output filename, error normalization and request IDs | T06 | HTTPX tests cover contract and representative errors; OpenAPI matches | 0.5–1 day |
| T08 | Build upload UI and request handling, all five states, input validation and deliberate retry | T07 | Browser can upload and convert; duplicate requests prevented; errors readable | 1 day |
| T09 | Add safe rendered preview, raw source, warnings, copy and Blob download | T08 | Download bytes equal source; malicious content stays inert; keyboard flow works | 0.5–1 day |
| T10 | Add workflow browser checks and run full fixture quality evaluation | T09 | Section 10 evidence recorded; regressions fixed within scope | 1–1.5 days |
| T11 | Package services and configure same-origin routing, TLS, body/rate/resource limits, logging and CI | T10 | Fresh deployment passes smoke checks and bounded concurrency test | 1–1.5 days |
| T12 | Write setup/runbook/privacy guidance; run acceptance demo; resolve release blockers | T11 | Definition of Done met; release candidate reproducible | 0.5–1 day |

Suggested commits follow these task boundaries. Every task should update relevant callers, tests, fixtures, API types, configuration, and documentation where affected; avoid unrelated refactoring.

### Milestones and estimate

| Milestone | Exit condition | Expected point in schedule |
|---|---|---|
| M1: feasibility | T01–T03 complete; engine and quality gate accepted | Days 2–4 |
| M2: backend slice | T04–T07 complete; upload returns bounded, tested Markdown | Days 5–9 |
| M3: usable product | T08–T10 complete; full browser workflow verified | Days 8–12 |
| M4: release candidate | T11–T12 complete; deployed acceptance checks pass | Days 10–15 |

Total baseline: approximately 9.5–15.5 working days; reserve another 2–3 days for extraction edge cases and deployment issues. Plan roughly 3–4 working weeks for one experienced developer, longer for someone learning the stack. OCR and a failed engine-quality/license gate require re-estimation. The critical path is fixtures → engine decision → bounded conversion → API → browser workflow → deployment acceptance.

## 9. Security, privacy, and operational requirements

- Validate bytes and actual parser results; extension/MIME checks are only preliminary signals.
- Never use the submitted filename as a filesystem path. Use generated temporary paths and shell-free subprocess arguments.
- Run the backend/container without elevated privileges; limit memory, CPU, process count and writable disk. Do not execute PDF scripts or attachments, follow document URLs, or fetch external assets.
- Apply upload limits at the proxy and application. Application byte counting alone occurs after some multipart handling, so parser/body limits and temporary-storage quotas also matter.
- Clean request files immediately after processing. Use an ephemeral temporary mount and startup cleanup of stale application-owned directories to cover crashes; document the recovery retention window rather than promise deletion at a precise instant.
- Log request ID, error code, duration, page count and byte counts. Exclude PDF contents, Markdown, raw parser errors, original filenames and unnecessary identifying data.
- Configure exact development CORS origins. Production uses same-origin routing; CORS is not an abuse-prevention mechanism.
- Return `no-store` for conversion results; exclude request bodies from proxy logging, tracing and backups.
- Explain that documents are uploaded to the backend, processed temporarily, and not retained as conversion history. Do not claim browser-only processing.
- Rate-limit public access and cap concurrent conversions before launch. Review dependency updates routinely and rerun quality fixtures after parser upgrades.

## 10. Verification and quality gate

### Fixture set

Use at least 12 synthetic, public-domain, or appropriately licensed PDFs with documented expected behavior:

1. Plain text across multiple pages.
2. Headings, paragraphs, bold text and lists.
3. A simple table with known cells.
4. A two-column page with known reading order.
5. Unicode text, including a non-Latin example and representative fonts.
6. Text containing Markdown punctuation and links.
7. An image-only scanned page.
8. Mixed selectable-text and image-only pages.
9. Blank pages and a document with no meaningful text.
10. Encrypted and malformed documents, plus disguised non-PDF input.
11. Files at/over size and page boundaries; long output and slow conversion cases.
12. Text containing hostile HTML, dangerous URLs, remote images and path-like filenames.

A single fixture category may need multiple small files. Generate boundary inputs where practical; never commit private documents or large binary collections.

### Conversion rubric

For each supported text fixture, define expected text blocks and their order. Require all expected blocks to appear in order after documented whitespace normalization. Check known heading/list markers and simple-table cell order explicitly. Verify Unicode preservation against the expected fixture text, and ensure fixture content is neither invented nor unexpectedly duplicated.

Use focused assertions rather than brittle snapshots of every whitespace character. A human review checks readability against the original PDF. Record unsupported structures instead of hiding them behind a single accuracy percentage. If two-column or complex-table output fails, either improve the engine configuration within scope or clearly exclude that document class before release.

### API and resource checks

- Verify valid upload, missing/multiple file handling, invalid PDF, encryption, all limits, no-text/mixed-page warnings, normalized errors and no-store headers.
- Force conversion timeout and worker crash; assert child termination, slot release and temporary-directory removal.
- Submit parallel requests and verify bounded admission plus responsive health checks. Measure process/container peak memory, not just Python allocations.
- Verify no sensitive content appears in logs and client filenames cannot escape the temporary workspace.
- Verify uploaded-file handles and temporary artifacts close on disconnect/error paths.

### Browser checks

- Upload → convert → inspect source and preview → copy → download.
- Download contents exactly match the returned UTF-8 Markdown; filename is safe.
- Scanned, mixed, oversized, server-error and offline cases have clear feedback.
- Keyboard-only and mobile-width use work; warnings and status are accessible.
- Hostile content cannot execute script or trigger document-supplied remote image requests.

### Initial performance target

On a recorded reference host, target completion within 10 seconds for a representative 10-page text PDF, and enforce the 30-second conversion deadline for all accepted inputs. Benchmark at least 20 representative runs and report median, p95, and peak memory. These are targets to validate; they are not measured promises. Reduce limits or redesign execution if the host cannot satisfy them.

## 11. Deployment and maintenance

Start with one container host behind a TLS reverse proxy: a Next.js service and a FastAPI service, with an ephemeral backend temp mount. Avoid short-lived serverless conversion functions until runtime, file-size, native-library and memory constraints have been proven suitable.

Configuration should include API base URL for development, allowed origins, file/page/output limits, conversion timeout, conversion concurrency and temp directory. Keep production secrets out of frontend public variables. Only expose configuration that operations actually needs.

CI should install locked dependencies, run backend checks, lint/type-check and build the frontend, and execute the critical browser workflow. Include a Linux container smoke test because development starts on Windows while deployment may use Linux.

The runbook should cover startup, configuration, logs by request ID, disk exhaustion, repeated timeouts, parser upgrades, incident cleanup and rollback to the prior image. Track success/error counts, latency, busy responses, timeouts and resource usage without storing document content.

Budget consists primarily of hosting and developer effort. There is no planned per-document AI API charge. Exact hosting expense depends on measured CPU/memory and traffic; any commercial parser license is separate. Estimate costs after T03 and before launch rather than selecting infrastructure from an untested traffic assumption.

## 12. Main risks and responses

| Risk | Response / decision point |
|---|---|
| Poor reading order or missing structure | Benchmark real document types before UI implementation; narrow support honestly |
| Unexpected parser licensing requirements | Resolve distribution/license intent in T03; change engine and estimate if necessary |
| Huge or malicious PDFs exhaust resources | Layer body, page, output, process, deadline and container limits |
| Users expect scanned text or embedded images | Show limitations before upload; page warnings; explicit later milestones |
| Worker hangs or crashes leave files behind | Parent supervision, guaranteed cleanup and ephemeral storage recovery |
| Public traffic exceeds one instance | Admission/rate limits first; add durable jobs only after measured need |
| Parser update changes output | Pin versions and rerun fixture quality checks before upgrades |

## 13. Later milestones with concrete tasks

These are optional extensions, excluded from the baseline estimate.

### OCR milestone: scanned PDF support

- O01: Collect scanned and mixed fixtures; define supported languages and acceptable text error levels.
- O02: Benchmark one local OCR engine against those fixtures, measuring runtime, memory, installation footprint and license compatibility.
- O03: Estimate whether OCR exceeds synchronous request limits. If so, complete the durable-jobs milestone first.
- O04: Detect pages/regions requiring OCR, preserve existing selectable text, and avoid duplicate extraction.
- O05: Expose supported OCR behavior in the UI; return page warnings and failures clearly.
- O06: Test language data packaging, skewed scans, poor resolution, mixed pages and timeout cleanup.
- Exit: scanned fixtures meet an agreed text-quality rubric on the deployment host; do not promise every language or handwritten text.

### Durable-jobs milestone: long documents or increased traffic

- J01: Confirm need from observed timeouts, concurrency or durability requirements.
- J02: Choose one durable queue and worker implementation; introduce job metadata and expiring storage only as required.
- J03: Replace synchronous submission with `202` plus job ID, bounded status polling and expiring result retrieval.
- J04: Add access controls for job status/results; an unguessable job ID alone is not sufficient protection for private documents.
- J05: Implement bounded retries, failure states, expiry cleanup and recovery after worker restart.
- J06: Update frontend/API contracts, tests and deployment together; verify no cross-user result access.

### Image export milestone

- I01: Define image selection and deduplication rules against sample PDFs.
- I02: Extract safe generated image filenames and relative Markdown references.
- I03: Package `.md` plus assets in a ZIP; preserve the plain `.md` option for text-only output.
- I04: Test archive paths, expanded-size limits, preview behavior and cleanup.

Do not start these milestones until release 1 passes acceptance or the project's required document types make one mandatory.

## 14. Definition of Done and immediate next step

- [ ] Engine decision and license/distribution intent recorded.
- [ ] All T01–T12 acceptance criteria satisfied.
- [ ] Upload, conversion, source/preview, copy and download work on the deployed build.
- [ ] Supported fixture outputs meet the rubric; known limitations are visible.
- [ ] Security boundaries, timeouts, admission limits and cleanup are verified.
- [ ] No uploaded contents are persisted in logs, history or backups.
- [ ] CI passes and a clean checkout can run from the README.
- [ ] Deployment, resource measurements and rollback procedure are documented.

The working converter passes focused synthetic fixtures. Expand the document
corpus and measure resource use on the deployment host before public release.

## 15. Official references

Reviewed while preparing this plan; recheck version-specific guidance when implementation starts.

- [Next.js installation and requirements](https://nextjs.org/docs/app/getting-started/installation)
- [FastAPI file uploads](https://fastapi.tiangolo.com/tutorial/request-files/)
- [FastAPI background tasks and heavy-computation caveat](https://fastapi.tiangolo.com/tutorial/background-tasks/) — ordinary post-response background tasks do not provide durable, isolated conversion jobs.
- [PyMuPDF Markdown API guidance](https://pymupdf.readthedocs.io/en/latest/pymupdf4llm/api.html)
- [PyMuPDF licensing FAQ](https://pymupdf.readthedocs.io/en/latest/faq/index.html)
- [pdfplumber documentation](https://github.com/jsvine/pdfplumber)
- [react-markdown documentation](https://github.com/remarkjs/react-markdown)
