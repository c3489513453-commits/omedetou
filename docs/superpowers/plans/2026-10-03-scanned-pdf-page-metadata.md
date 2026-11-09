# Scanned PDF Page Metadata Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Convert a user-selected scanned-PDF page range into `ExtractionEnvelope 1.1`, with every text block linked to its PDF page, original page image, declared N level, and automatically detected printed book page.

**Architecture:** A local Python preprocessing layer owns file fingerprinting, page rendering, footer crops, MinerU page-number OCR, sequence reconciliation, and per-page envelope assembly. MinerU remains the only OCR engine. The preprocessor never guesses unresolved metadata: it records evidence and emits review states for downstream Dify and admin consumers.

**Tech Stack:** Python 3.12, `pypdfium2`, Pillow, existing MinerU 4.0.8 CLI, Python `unittest`, PowerShell launchers, JSON.

**Spec:** `docs/superpowers/specs/2026-10-03-scanned-pdf-page-metadata-design.md`

## Global Constraints

- The operator supplies a PDF page range and one authoritative level from `N1` through `N5`.
- `pdf_page` is one-based and is never substituted for the book's printed page.
- The final card's `source.page` may come only from `printed_page` on the grammar-title block.
- `inferred` always requires review; `unresolved` cannot become a formally valid scanned card.
- Footer OCR reuses the installed MinerU runtime; do not add a second OCR engine.
- Page images and generated OCR results remain Git-ignored and are referenced by relative path only.
- Output identity uses the PDF file bytes' SHA-256, not the source path.
- Ordinary PDF and XMind adapters also emit the fixed `source_context` shape, with irrelevant values set to `null`.
- Tests use synthetic pages and short invented text. Do not commit copyrighted book pages.
- Preserve existing final JSON Schema 1.0. This plan changes the intermediate envelope only.

## Review Focus

- Replacing a PDF at the same path must produce a different content fingerprint and output directory.
- A footer digit is accepted only when its block type, location, value, and page sequence are plausible.
- Missing OCR on one page may be inferred only from consistent neighboring pages; otherwise it remains unresolved.
- Each body block must retain the exact page context of the rendered page that produced it.
- Existing MinerU Markdown and XMind preparation commands must keep working after the 1.1 migration.
- A failed or partial OCR run must not overwrite an existing successful output.

---

## File Structure

- `pyproject.toml` — declare direct rendering/image dependencies used by application code.
- `src/omedetou_cards/fingerprint.py` — streaming SHA-256 over source bytes.
- `src/omedetou_cards/envelope.py` — envelope 1.1 source-context data types and serialization.
- `src/omedetou_cards/scanned_pages.py` — range validation, rendering, crops, OCR JSON parsing, detection, reconciliation, and envelope assembly.
- `src/omedetou_cards/cli.py` — `prepare-scanned` command.
- `scripts/cards/cards.ps1` — beginner-facing scanned-PDF command wrapper.
- `tests/cards/test_fingerprint.py` — same-path replacement regression.
- `tests/cards/test_envelope.py` — fixed 1.1 shape and adapter compatibility.
- `tests/cards/test_scanned_pages.py` — page detection, sequence, and assembly tests.
- `tests/cards/fixtures/mineru-page-number.json` — small invented MinerU middle-JSON fixture.
- `docs/scanned-pdf-usage.md` — operator instructions and status meanings.

### Task 1: Content fingerprint and immutable run identity

**Files:**
- Create: `src/omedetou_cards/fingerprint.py`
- Create: `tests/cards/test_fingerprint.py`
- Modify: `scripts/mineru/parse-file.ps1`

**Interfaces:**
- `file_sha256(path: Path) -> str` returns lowercase hexadecimal SHA-256.
- `content_run_id(path: Path) -> str` returns a short, filesystem-safe identifier derived from file bytes.

- [ ] **Step 1: Write failing fingerprint tests**

Cover identical bytes at different paths, changed bytes at the same path, chunked reading of a non-empty file, and a missing-file error.

- [ ] **Step 2: Run the focused test and verify failure**

Run: `.\.venv\Scripts\python.exe -m unittest tests.cards.test_fingerprint -v`
Expected: FAIL because the module does not exist.

- [ ] **Step 3: Implement streaming content hashing**

Read in bounded chunks, return the full digest for metadata, and derive a stable short run directory without reading the whole PDF into memory.

- [ ] **Step 4: Replace path hashing in the MinerU launcher**

Make the launcher obtain the content-based run ID. Preserve existing output folders; never delete or silently overwrite a different run.

- [ ] **Step 5: Run the focused tests**

Run: `.\.venv\Scripts\python.exe -m unittest tests.cards.test_fingerprint -v`
Expected: PASS.

### Task 2: Upgrade the common intermediate envelope to 1.1

**Files:**
- Modify: `src/omedetou_cards/envelope.py`
- Modify: `src/omedetou_cards/mineru_markdown.py`
- Modify: `src/omedetou_cards/xmind.py`
- Create or modify: `tests/cards/test_envelope.py`
- Modify: relevant MinerU/XMind adapter tests under `tests/cards/`

**Interfaces:**
- `PageDetection(status, raw_text, confidence, issues)` with status in `detected|inferred|unresolved|confirmed`.
- `SourceContext(level, pdf_page, printed_page, page_image_ref, page_detection)`.
- Every serialized block contains `source_context`; irrelevant values serialize as `null`.
- `ExtractionEnvelope.envelope_version` defaults to `1.1`.

- [ ] **Step 1: Write failing envelope-shape tests**

Assert exact keys for scanned, ordinary-PDF, and XMind blocks; reject invalid levels, zero/negative pages, invalid confidence values, and unknown detection statuses.

- [ ] **Step 2: Run adapter tests and verify the intended failures**

Run: `.\.venv\Scripts\python.exe -m unittest discover -s tests/cards -p "test_*envelope*.py" -v`
Expected: FAIL on missing 1.1 fields.

- [ ] **Step 3: Implement immutable data types and serialization**

Keep validation close to the data types. Use fixed keys in JSON rather than omitting `null` fields.

- [ ] **Step 4: Update ordinary PDF and XMind adapters**

Emit empty `source_context` objects without changing extracted text or XMind paths.

- [ ] **Step 5: Run all card foundation tests**

Run: `.\.venv\Scripts\python.exe -m unittest discover -s tests/cards -v`
Expected: PASS, including existing 1.0 final-card tests.

### Task 3: Render selected PDF pages and create auditable footer crops

**Files:**
- Modify: `pyproject.toml`
- Create: `src/omedetou_cards/scanned_pages.py`
- Create: `tests/cards/test_scanned_pages.py`

**Interfaces:**
- `PdfPageRange(start: int, end: int)` uses inclusive, one-based pages.
- `render_page_range(pdf, page_range, output_dir) -> list[RenderedPage]`.
- `create_footer_crops(rendered_page) -> list[FooterCrop]` returns left, center, right, and expanded-bottom candidates.

- [ ] **Step 1: Write failing range and crop tests**

Cover start greater than end, page zero, end beyond the document, exact one-page selection, crop names, crop bounds, and stable image references.

- [ ] **Step 2: Run the focused tests and verify failure**

Run: `.\.venv\Scripts\python.exe -m unittest tests.cards.test_scanned_pages.PageRenderingTests -v`
Expected: FAIL because rendering functions do not exist.

- [ ] **Step 3: Declare direct dependencies**

Declare compatible `pypdfium2` and Pillow ranges because application code imports them directly; do not rely on MinerU's transitive installation.

- [ ] **Step 4: Implement rendering and crops**

Render at a resolution suitable for small footer digits. Write into a staging directory and return relative references intended for later admin display.

- [ ] **Step 5: Run focused tests**

Run: `.\.venv\Scripts\python.exe -m unittest tests.cards.test_scanned_pages.PageRenderingTests -v`
Expected: PASS.

### Task 4: Parse MinerU page-number evidence and rank candidates

**Files:**
- Modify: `src/omedetou_cards/scanned_pages.py`
- Create: `tests/cards/fixtures/mineru-page-number.json`
- Modify: `tests/cards/test_scanned_pages.py`

**Interfaces:**
- `read_middle_json(path: Path) -> list[OcrBlock]` preserves block type, text, and normalized bounding box.
- `detect_printed_page(crop_results: list[CropOcrResult]) -> PageDetection`.
- MinerU invocation requests `middle_json`, OCR mode, basic tier, and disabled image analysis for footer crops.

- [ ] **Step 1: Write failing detection tests**

Cover an explicit `page_number` block, left/right page positions, whitespace and full-width digits, competing body numbers, Roman numerals, implausibly large values, and no candidate.

- [ ] **Step 2: Run the detection tests and verify failure**

Run: `.\.venv\Scripts\python.exe -m unittest tests.cards.test_scanned_pages.PageDetectionTests -v`
Expected: FAIL.

- [ ] **Step 3: Implement middle-JSON parsing and conservative ranking**

Prefer MinerU `page_number` blocks. Require a positive integer and footer location. Preserve `raw_text`; set confidence to `null` when MinerU does not provide one rather than inventing a score.

- [ ] **Step 4: Add a subprocess boundary for footer OCR**

Resolve the project MinerU executable, set the project-local MinerU home/model source, capture exit status and diagnostics, and never interpret a failed command as an empty successful page.

- [ ] **Step 5: Run focused tests**

Run: `.\.venv\Scripts\python.exe -m unittest tests.cards.test_scanned_pages.PageDetectionTests -v`
Expected: PASS.

### Task 5: Reconcile page numbers across the selected sequence

**Files:**
- Modify: `src/omedetou_cards/scanned_pages.py`
- Modify: `tests/cards/test_scanned_pages.py`

**Interfaces:**
- `reconcile_printed_pages(pages: list[PageResult]) -> list[PageResult]`.
- A gap is inferred only when reliable neighbors imply the same value.

- [ ] **Step 1: Write failing sequence tests**

Cover `4, missing, 6 -> inferred 5`; leading/trailing missing pages; conflicting `4, 9, 6`; duplicate detections; section resets; and multiple consecutive missing pages.

- [ ] **Step 2: Run the sequence tests and verify failure**

Run: `.\.venv\Scripts\python.exe -m unittest tests.cards.test_scanned_pages.PageSequenceTests -v`
Expected: FAIL.

- [ ] **Step 3: Implement conservative reconciliation**

Never rewrite a detected value silently. Mark conflicts in `issues`; leave ambiguous gaps `unresolved`. Every inferred result records the neighboring evidence in its issue text.

- [ ] **Step 4: Run focused tests**

Run: `.\.venv\Scripts\python.exe -m unittest tests.cards.test_scanned_pages.PageSequenceTests -v`
Expected: PASS.

### Task 6: Assemble per-page MinerU body output into Envelope 1.1

**Files:**
- Modify: `src/omedetou_cards/scanned_pages.py`
- Modify: `src/omedetou_cards/cli.py`
- Modify: `tests/cards/test_scanned_pages.py`

**Interfaces:**
- `prepare_scanned_pdf(input_path, page_range, level, output_dir) -> Path`.
- Document metadata includes `type`, `content_fingerprint`, `declared_level`, and `requested_pdf_pages`.
- Body blocks inherit exactly one page's `SourceContext`.

- [ ] **Step 1: Write failing assembly tests with a fake MinerU runner**

Assert block-to-page mapping, page image references, document metadata, warnings for inferred/unresolved pages, preservation of a heading-less continuation block, and atomic output publication.

- [ ] **Step 2: Run the assembly tests and verify failure**

Run: `.\.venv\Scripts\python.exe -m unittest tests.cards.test_scanned_pages.EnvelopeAssemblyTests -v`
Expected: FAIL.

- [ ] **Step 3: Implement per-page body parsing and assembly**

Parse pages independently so page provenance cannot be lost. Keep heading-less first-page text as a candidate fragment; downstream extraction decides whether it belongs to a prior grammar entry.

- [ ] **Step 4: Implement atomic run output**

Write images, OCR evidence, manifest, and envelope to a staging directory. Rename into the content-fingerprint run directory only after every requested page has a recorded result.

- [ ] **Step 5: Run focused tests**

Run: `.\.venv\Scripts\python.exe -m unittest tests.cards.test_scanned_pages.EnvelopeAssemblyTests -v`
Expected: PASS.

### Task 7: Add the beginner-facing command and diagnostics

**Files:**
- Modify: `src/omedetou_cards/cli.py`
- Modify: `scripts/cards/cards.ps1`
- Create: `docs/scanned-pdf-usage.md`
- Modify: CLI tests under `tests/cards/`

**Interfaces:**
- Command: `cards.ps1 prepare-scanned -Input <pdf> -PdfStart <n> -PdfEnd <n> -Level N1 -Output <dir>`.
- Success output reports envelope path, fingerprint, page count, detected/inferred/unresolved counts, and the review requirement.

- [ ] **Step 1: Write failing CLI tests**

Cover missing arguments, invalid level, reversed range, missing file, a fake successful run, and a failed MinerU subprocess.

- [ ] **Step 2: Run CLI tests and verify failure**

Run: `.\.venv\Scripts\python.exe -m unittest discover -s tests/cards -p "test_*cli*.py" -v`
Expected: FAIL on the absent command.

- [ ] **Step 3: Implement the CLI and wrapper**

Use Chinese operator-facing errors. Do not expose stack traces for ordinary input mistakes. Return non-zero on partial or failed preprocessing.

- [ ] **Step 4: Write usage and recovery instructions**

Explain PDF range vs. book page, N-level authority, four status values, output locations, reruns after replacing a PDF, and what requires manual review.

- [ ] **Step 5: Run CLI and full unit tests**

Run: `.\.venv\Scripts\python.exe -m unittest discover -s tests/cards -v`
Expected: PASS.

### Task 8: Verify against the current no-watermark PDF

**Files:**
- Modify: `docs/project-complete-handoff-2026-09-29.md` with results only after verification.
- Do not commit: source PDF, rendered pages, MinerU output, or final extracted book text.

- [ ] **Step 1: Select a small representative range**

Use pages that include left/right footer placement, at least one clearly visible printed page, and a grammar entry crossing a page boundary. Record only page numbers and status counts in the repository.

- [ ] **Step 2: Run the real preprocessing command**

Expected: Envelope 1.1 exists under the content fingerprint; each block has page provenance; no old watermarked output is reused.

- [ ] **Step 3: Manually compare the evidence images**

Verify each detected/inferred printed page against the visible footer. Any mismatch becomes a failing regression fixture expressed with synthetic data.

- [ ] **Step 4: Run the complete regression suite**

Run: `.\.venv\Scripts\python.exe -m unittest discover -s tests -v`
Run: `git diff --check`
Expected: all tests PASS and no whitespace errors.

- [ ] **Step 5: Request code review before integration**

Review especially content isolation, page-number false positives, unresolved-page behavior, and copyright-safe committed fixtures.
