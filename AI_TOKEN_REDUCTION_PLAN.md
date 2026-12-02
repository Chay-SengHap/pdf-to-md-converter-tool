# Pdf2Md — AI Token Reduction Plan

Prepared: December 2, 2026  
Status: Proposed; no features in this plan have been implemented yet

## 1. Purpose

Help users turn PDFs into compact, relevant text they can send to an AI without unnecessary document content or visual processing.

The primary outcome is fewer input tokens while retaining the information needed for the user's question. A smaller download is not sufficient evidence of success.

This plan updates the product priorities in [IMPROVEMENT_PLAN.md](IMPROVEMENT_PLAN.md). Page/section selection, conservative cleanup, and token measurement now take priority over image export and batch conversion. [PROJECT_PLAN.md](PROJECT_PLAN.md) remains the reference for the existing architecture and operational requirements.

## 2. Important boundaries

- Markdown is a readable text format, not a compression algorithm. The same paragraphs can still require roughly similar text token counts after conversion.
- Some AI services process PDFs using text and page images. Text-only input can avoid that visual processing, but behavior varies by service and input method.
- Token counts depend on the model's tokenizer and the exact text submitted. A text count does not include system instructions, conversation history, images, or the response.
- Selecting less content saves context by omitting information. The user must be able to review what will be excluded.
- OCR makes scanned text editable; it does not summarize it or guarantee fewer tokens than an existing text extraction.
- Do not claim a fixed savings percentage without measuring the same document and task through comparable input methods.

Reference: [OpenAI file-input documentation](https://developers.openai.com/api/docs/guides/file-inputs) describes PDF processing with extracted text and page images. This is an example of service behavior, not a guarantee about all AI applications.

## 3. Current foundation

Pdf2Md already supports selectable-text PDF conversion, editable Markdown, preview, copy, download, page warnings, and protection for unexported edits.

The current backend returns one combined Markdown string. It does not expose page-level content for selection, perform OCR, or count tokens. Images are omitted, which can lose important visual information even when text conversion succeeds.

Retain the existing 10 MiB and 50-page source limits until performance measurements justify changes.

## 4. Prioritized scope

| Priority | Feature | Why it matters | Minimum useful version |
|---|---|---|---|
| 1 | Page and section selection | Users often need only part of a document for a question. Sending less relevant text directly reduces input context. | Select a contiguous source-page range first; add detected-heading selection after page selection is reliable. |
| 2 | Conservative text cleanup | Repeated document furniture and extraction artifacts add noise and unnecessary text. | Optional removal of verified repeated headers/footers and redundant blank lines, with a before/after review. |
| 3 | Model-specific token measurement | Users need evidence of text savings before exporting. | Support one explicitly named model/tokenizer, comparing full extraction with the final draft. |
| 4 | Local OCR | Scans and screenshots otherwise require visual input or a separate tool. | Optional OCR on selected pages without usable text, with one agreed initial language and review warnings. |
| 5 | Selective handling of meaningful visuals | Dropping charts and diagrams can remove the answer to the user's question. | Show available captions, source-page references, and warnings for visuals requiring manual review. |

Do not build a universal semantic search system, vector database, or AI summarizer for the first release. Manual selection is the smallest useful way to reduce context.

## 5. Proposed user workflow

1. Upload a PDF within the existing limits.
2. Choose all pages or a contiguous range, such as pages 3–8.
3. Convert selected pages and review extraction warnings.
4. Optionally apply cleanup, inspect the proposed changes, and keep or discard them.
5. Edit the Markdown and inspect its preview.
6. See the selected tokenizer's count for the full text baseline and final draft.
7. Copy or download only the final text intended for the AI.
8. If an important figure is missing, inspect its source page and send that specific figure separately when necessary.

Keep initial selection and cleanup understandable without requiring an account or an AI API key.

## 6. Delivery phases and acceptance criteria

### Phase 1 — Baseline and page selection

Tasks:

- Collect permission-safe samples covering ordinary text, repeated headers, tables, scans, and diagrams.
- Define a small set of questions and the document information needed to answer them.
- Preserve page boundaries and original page numbers in backend extraction results.
- Add a validated contiguous page range to the conversion request and interface.
- Preserve whole-document conversion for existing callers that omit a range.
- Establish the full-document text baseline using the same extraction and formatting rules as selected output.

Acceptance criteria:

- The server rejects malformed, reversed, and out-of-bounds ranges with actionable errors.
- Upload and source-page limits apply to the entire PDF, even when a small range is selected.
- Selected output contains only requested pages, in source order.
- Source-page count and selected-page count are clearly distinguished.
- Warnings refer to original PDF page numbers.
- Changes to selection cannot silently discard manual edits.
- Baseline extraction work stays within the existing conversion deadline; if it cannot complete, the UI reports that a comparison is unavailable.

### Phase 2 — Cleanup and token measurement

Tasks:

- Detect repeated text at consistent top/bottom page positions rather than deleting every repeated sentence.
- Offer detected header/footer removal as an optional operation.
- Remove redundant blank lines while preserving Markdown structure.
- Show proposed removals before applying cleanup and allow users to return to the pre-cleanup draft.
- Choose one target model/tokenizer based on the user's intended AI service.
- Count the full text baseline and current draft with the same tokenizer.
- Display count differences and the exact comparison scope.

Acceptance criteria:

- Cleanup is opt-in and does not overwrite the original extraction.
- Tables, lists, code indentation, meaningful line breaks, and unique body text survive supported cleanup operations.
- Header/footer detection uses source-page positions and does not rely on repetition alone.
- Documents with too few pages or uncertain patterns do not trigger automatic header/footer removal.
- Preview, token measurement, copy, and download all reflect the same edited draft.
- The tokenizer/model is named next to the count.
- Counting does not send document content to an external AI provider.
- Token counting has an explicit input-size limit and remains responsive for supported output sizes.
- Empty drafts, unchanged drafts, and drafts longer than the baseline are handled correctly.
- A zero-token baseline shows no percentage calculation; longer drafts show an increase rather than misleading savings.

Measurement:

```text
text tokens removed = baseline text tokens - final draft text tokens
text reduction (%) = (text tokens removed / baseline text tokens) × 100
```

Only calculate the percentage when the baseline is greater than zero. Label it as a comparison of extracted text, not an estimate of total PDF processing savings or total conversation cost. Keep the full-document baseline separate from the editable draft.

**Recommended next release:** Phases 1 and 2. They provide useful context reduction without introducing OCR infrastructure or paid AI calls.

### Phase 3 — Heading-based section selection

Tasks:

- Build a selectable outline from detected headings.
- Let users review section text before including or excluding it.
- Reuse page-level extraction data and the same token-count comparison.

Acceptance criteria:

- Selected sections preserve their headings and body text in document order.
- Content before the first heading remains visible and selectable.
- Missing or uncertain headings fall back to page selection and manual editing.
- The interface does not promise reliable semantic sections for every PDF layout.
- Changes to section selection protect unexported edits.

### Phase 4 — Local OCR and visual review

Tasks:

- Evaluate a local OCR engine against scanned samples and the agreed initial language.
- Make OCR optional and apply it only to selected pages without usable text initially.
- Clearly explain that text inside images on otherwise selectable-text pages is outside this initial OCR scope.
- Retain source-page references and label OCR-derived content for review.
- Surface available captions and missing-visual warnings without inventing descriptions.

Acceptance criteria:

- Scanned text can be exported as editable text without sending the page to an external AI service.
- Existing selectable text is not duplicated by OCR.
- Blank pages and OCR failures receive appropriate warnings.
- OCR output preserves numbers, units, and reading order well enough to pass the agreed sample review; uncertain results are flagged.
- Runtime, memory, dependency licensing, language support, and cleanup behavior are evaluated before release.
- OCR execution has bounded resource usage and a deadline; longer processing requires an explicit architecture decision.
- Captions are preserved when reliably extracted, and meaningful visual omissions remain visible to the user.
- The tool never presents OCR labels alone as a complete interpretation of a chart or diagram.

## 7. Image strategy for this goal

| Content | Preferred treatment | Limitation |
|---|---|---|
| Decorative images and logos | Exclude from AI-oriented text output | Repeated branding may still need conservative cleanup. |
| Scanned text pages | Optional local OCR, followed by user review | Recognition errors can change names, numbers, and meaning. |
| Screenshots containing text | Later targeted region OCR, if demand warrants it | Not covered by the initial page-without-text OCR scope. |
| Charts and diagrams | Preserve available captions and flag source pages for review | OCR alone does not reliably recover relationships, axes, or trends. |
| Tables containing selectable text | Preserve structured text where extraction is reliable | Complex or image-based tables need review. |

Image ZIP export can remain a later convenience feature. Avoid embedding images as base64 in Markdown: that does not produce compact text context.

## 8. Implementation areas

| Area | Expected work |
|---|---|
| Frontend converter | Range/section selection, cleanup review, token display, and edit protection |
| Conversion worker | Page-level extraction data, positional cleanup candidates, and later OCR |
| Conversion API | Validated selection options, original-page references, and comparison metadata |
| Token counting | One appropriate tokenizer, exact draft input, input limits, and clear model labeling |
| Tests and fixtures | Selection boundaries, cleanup regressions, count comparison, OCR samples, and exact export consistency |
| Documentation | Supported languages and layouts, count limitations, privacy behavior, and updated API contract |

Reuse the current Next.js/FastAPI structure. Evaluate a tokenizer dependency only when implementing measurement; choose one matching the target model rather than building a token estimator from character counts. No database or external AI API is required for the recommended next release.

## 9. Validation and success measures

Use the same permission-safe PDF samples and fixed questions before and after changes.

| Measure | Method | Desired outcome |
|---|---|---|
| Text context size | Compare full extracted text and final draft with the same tokenizer | Fewer tokens for tasks needing only part of a document |
| Information retention | Check that selected output contains the facts needed for the fixed questions | Relevant facts retained, omissions visible |
| Cleanup correctness | Review proposed deletions against original pages | Repeated furniture removed without deleting meaningful content |
| Export consistency | Compare counted draft with copied/downloaded content | Exact text agreement |
| User effort | Observe selection, review, and export | Less effort than manually copying from the PDF |
| Processing resources | Measure runtime and peak memory on the intended host | Stay within measured budgets |

If a later evaluation uses a paid AI API, record the provider, model, input method, prompt, output limit, usage reporting, and evaluation date. Compare answer quality as well as input usage. That experiment requires a separate decision about provider, credentials, document permission, and spending; it is not necessary for local text-count verification.

Do not set a public savings target until the baseline is measured. Do not claim that removing whitespace alone will create large reductions.

## 10. Risks and safeguards

- **Missing context:** Keep selection visible and let users inspect omitted pages or sections.
- **Destructive cleanup:** Make removal optional, reviewable, and reversible before export.
- **Misleading counts:** Name the tokenizer and distinguish text reduction from total request usage.
- **OCR mistakes:** Label OCR output and prompt review of important names, values, and units.
- **Missing visual meaning:** Flag relevant figures rather than silently claiming complete extraction.
- **Privacy:** Keep files temporary, avoid content logging, and do not introduce external OCR or AI uploads by default.
- **Performance:** Retain input limits and bounded conversion execution; profile OCR before changing architecture.
- **Unsafe preview:** Preserve existing protections against raw HTML, script links, and remote image loading.

## 11. Deferred features

Defer AI summarization, automatic diagram descriptions, embeddings, vector search, persistent document history, accounts, batch conversion, and image ZIP export until the core selection/cleanup/counting workflow is validated.

Summarization can shorten text further, but it loses detail and an AI-generated summary has an initial processing cost. It should be an explicit later option rather than the default conversion behavior.

## 12. Immediate backlog

1. Identify the AI service/model users intend to send the result to.
2. Assemble permission-safe benchmark PDFs and representative questions.
3. Define page-level extraction and selection API changes while retaining existing callers.
4. Implement validated page ranges and protect edits when selections change.
5. Add optional, reviewable cleanup.
6. Add one tokenizer and honest baseline/final-draft comparisons.
7. Verify relevant information retention, export consistency, and performance.
8. Use observed failures to prioritize section selection and local OCR.

Planning limitation: No token savings, OCR quality, or performance results have been measured for these proposed features. Remaining estimates and scope should be confirmed during implementation.
