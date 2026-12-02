# PDF to Markdown — Improvement Plan

Prepared: December 2, 2026  
Status: In progress; gallery-inspired UI, editable Markdown, and clearer results implemented

Priority update: The product's main purpose is preparing compact context for AI.
Follow [AI_TOKEN_REDUCTION_PLAN.md](AI_TOKEN_REDUCTION_PLAN.md) for the next
milestones: page/section selection, optional cleanup, token measurement, and local
OCR. That plan takes precedence over the remaining feature order below.

Implementation update — December 2, 2026: The converter now supports source editing,
preview of edits, copy/download of edited content, unexported-edit safeguards,
source-page summaries, and actionable missing-text warnings. The responsive UI
uses a minimal editorial gallery theme. Benchmark collection and extraction
accuracy improvements remain pending, along with Phases 3 and 4 below.

## 1. Product goal

Help users produce Markdown they can confidently reuse, with less time spent checking and repairing conversion errors.

The current simple interface is a useful foundation. Improvements should first address output quality and the review workflow, then expand the types and volume of documents supported.

This document prioritizes improvements beyond the current implementation. [PROJECT_PLAN.md](PROJECT_PLAN.md) remains the reference for the original architecture, API contract, and release requirements. Update that plan when an improvement changes those decisions.

## 2. Current capabilities and gaps

The project currently provides:

- One PDF per conversion, up to 10 MiB and 50 pages.
- Extraction of selectable text with best-effort headings, paragraphs, lists, and detected tables.
- Rendered Markdown preview and read-only source view.
- Copy and UTF-8 Markdown download.
- Page-specific warnings when no extractable text is found.
- Temporary server-side processing with bounded concurrency and a conversion deadline.

The main gaps are:

- Reading order and formatting can lose fidelity on columns, complex tables, and other layouts.
- Users cannot edit Markdown inside the app.
- Users cannot compare the original PDF and the result inside the same workspace.
- Scanned documents require OCR outside the app; images are omitted.
- Users must repeat the workflow for each file and convert the whole document.

These observations come from source and documentation review. User demand and real-document conversion quality still need validation.

## 3. Prioritized improvements

| Priority | Improvement | Reason | Minimum useful scope | Relative effort |
|---|---|---|---|---|
| 1 | Conversion accuracy | Missing content and incorrect structure undermine the core purpose of the tool. | Establish a PDF benchmark, identify common failures, and improve the highest-impact reading-order, heading, and simple-table issues. | Medium–large; depends on benchmark findings |
| 2 | Editable Markdown with live preview | Users currently need another tool to repair even small formatting mistakes. | Add an editable source view; preview, copy, and download use the edited content. | Small–medium |
| 3 | Clearer results and warnings | Users need to understand what was converted and which pages need review. | Display page counts, pages without extractable text, and actionable warnings. | Small |
| 4 | Side-by-side PDF review | Comparing the original with the output helps users find omissions and formatting errors. | Display the uploaded PDF beside the Markdown workspace on desktop, with tabs on smaller screens. | Medium |
| 5 | Page-range selection | Users may need only a chapter or a few pages, reducing cleanup and conversion work. | Support a contiguous range such as `2–8`, with server-side validation. | Medium |
| 6 | Optional OCR | Scanned documents currently block users from completing the task inside the app. | Process pages without selectable text on request, starting with one agreed language. | Large |
| 7 | Batch conversion | Repeating the same workflow is inefficient for users with several files. | Add a small sequential queue, per-file results, and a ZIP download. | Medium–large |

Effort labels are planning estimates, not delivery commitments. Confirm estimates after defining each feature and evaluating technical uncertainties.

## 4. Delivery phases

### Phase 1 — Establish the quality baseline

**Purpose:** Identify the conversion problems that matter before changing the extraction engine or adding features.

Tasks:

- Collect permission-safe PDFs representing reports, lists, tables, multiple columns, scanned pages, and relevant languages.
- Define expected text and structure for each sample, using manual review where exact output varies.
- Record missing text, duplicated text, reading-order errors, heading errors, and table issues.
- Record conversion duration and peak memory on the intended host.
- Observe a few intended users completing upload, review, correction, and download.
- Rank observed problems by frequency and impact.

Acceptance criteria:

- The benchmark contains representative documents and documented expected results.
- Each important failure can be reproduced with an identified sample.
- Baseline quality and performance results are recorded.
- The next accuracy changes target observed failures rather than assumed needs.

### Phase 2 — Release the review-and-correct workflow

**Purpose:** Improve the core result and let users repair remaining errors without leaving the app.

Scope:

- Fix the highest-impact accuracy problems found in Phase 1.
- Replace the read-only source view with an editable Markdown field.
- Render preview from the edited Markdown.
- Copy and download the edited content.
- Add a concise conversion summary and actionable warnings.

Acceptance criteria:

- Selected benchmark failures improve without introducing material regressions in previously supported samples.
- Editing source updates the preview, and copy/download match the edited text exactly.
- Switching between source and preview preserves edits.
- Replacing a document or starting another conversion warns before discarding unsaved edits.
- The interface states that results are held in browser memory and are lost on reload.
- Warnings identify affected source pages and distinguish pages without text from confirmed scanned pages.
- Preview retains the existing protections against untrusted Markdown, raw HTML, and remote image loading.
- The workflow remains usable with a keyboard and on small screens.

**Release decision:** This is the recommended next release. Complete its scope before adding OCR or batch processing.

### Phase 3 — Make document review more efficient

**Purpose:** Reduce comparison and cleanup effort for longer documents.

Scope:

- Add original-PDF viewing beside the Markdown workspace.
- Add contiguous page-range selection.

Acceptance criteria:

- Users can inspect the original and output together on desktop and switch views on smaller screens.
- A clear fallback is available if the browser cannot display the PDF.
- Temporary browser object URLs are released when the file changes or the viewer closes.
- The backend rejects malformed, reversed, empty, and out-of-bounds ranges with actionable errors.
- Output contains only selected pages; warnings retain original PDF page numbers.
- Total source pages and converted pages are clearly distinguished.
- Existing whole-document conversion remains available, and upload/page limits remain explicit.

### Phase 4 — Expand supported workloads

**Purpose:** Support more document types or repeated conversions when user evidence justifies the work.

Choose the next feature based on demand:

- Prioritize OCR if scanned documents are a frequent blocker.
- Prioritize batch conversion if repeated uploads are a frequent source of effort.

OCR acceptance criteria:

- Users explicitly select OCR, with the initially supported language stated.
- Pages without selectable text can produce OCR text without duplicating existing selectable text.
- Blank pages and uncertain recognition receive appropriate messaging.
- OCR output is labeled as requiring review.
- Quality, runtime, memory, dependency licensing, and privacy implications are evaluated before release.
- Processing deadlines, resource limits, and temporary-file cleanup cover OCR execution.

Batch acceptance criteria:

- File-count and aggregate-size limits are defined and enforced.
- Each file has its own queued, converting, completed, or failed status.
- One failed conversion does not discard successful results.
- Users can download individual outputs or a ZIP with unique, safe filenames.
- Processing respects backend capacity and retains existing validation and cleanup behavior.

## 5. Implementation scope and dependencies

| Area | Expected changes |
|---|---|
| Frontend converter | Editing state, preview, result summary, PDF viewer, page selection, and later batch states |
| Conversion worker | Benchmark-driven extraction fixes, selected-page processing, and later optional OCR |
| Conversion API | Validated page options, page metadata, and any later workload changes |
| Tests and fixtures | Representative PDFs, extraction regressions, API validation, and critical browser workflows |
| Documentation | Supported formats, limits, privacy behavior, API changes, and updated architecture decisions |
| Deployment | Measured resource budgets and existing public-release requirements; revisit for OCR and batch workloads |

Reuse the current Next.js and FastAPI structure. Add dependencies only when the chosen feature requires them. A database, accounts, or a durable queue are not prerequisites for the recommended next release.

## 6. Success measures

| Measure | What to record | Desired direction |
|---|---|---|
| Extraction quality | Missing/duplicated text and structural errors on the fixed benchmark | Fewer errors |
| Correction effort | Time users spend fixing output before download | Less time |
| Workflow completion | Observed users reaching a usable download | More successful completions |
| Conversion reliability | Successes and failures by document type and error category | Fewer unexpected failures |
| Performance | Conversion duration and peak memory on the intended host | Stay within measured resource budgets |

Establish baselines before setting numeric targets. Begin with benchmark results and moderated sessions; production analytics are optional and must not collect uploaded document contents.

## 7. Risks and release controls

| Risk | Response |
|---|---|
| Accuracy fixes help one layout but damage another | Run the same representative benchmark before and after each extraction change. |
| Users lose manual edits | Protect replacement and reconversion actions; clearly explain browser-memory storage. |
| A result summary implies unsupported accuracy guarantees | Report observable facts and warnings; omit a confidence score until it can be validated. |
| OCR exceeds current request deadlines or host capacity | Measure first, then decide whether limits or processing architecture must change. |
| Batch uploads overload the backend | Bound queued work and preserve backend admission limits. |
| New preview or viewer behavior weakens content safety | Preserve untrusted-content handling and verify malicious-content cases. |
| Public hosting begins before operational safeguards are ready | Complete the original plan's TLS, upload/rate/resource limits, isolation, and deployment verification before public release. |

## 8. Deferred work

Defer accounts, persistent cloud history, billing, administration dashboards, AI rewriting, image export, and advanced equation reconstruction until user demand justifies their cost and maintenance.

Avoid a visual redesign as the main milestone. Improve clarity, accessibility, and layout as needed for the review workflow, while keeping conversion quality as the primary outcome.

## 9. Immediate next actions

1. Identify the initial audience and collect permission-safe sample documents.
2. Establish the quality and performance baseline.
3. Select the most frequent, highest-impact extraction failures for the next release.
4. Implement editing and clearer conversion results alongside those fixes.
5. Validate the full upload → convert → review → edit → download workflow.
6. Use findings to confirm the order of side-by-side review, page selection, OCR, and batch conversion.

## 10. Planning limitations

The original roadmap was based on source and documentation review. The implemented UI and editing workflow have since been built and checked in a browser with a synthetic PDF. User interviews and a representative real-document benchmark are still pending, so remaining priorities and effort estimates are provisional. Public deployment remains outside this implementation.
