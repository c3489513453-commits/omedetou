# Admin Source Processing Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a local-admin “资料解析” workflow that turns ordinary PDF, scanned PDF, and XMind uploads into validated grammar cards in SQLite without manual file handoffs.

**Architecture:** A persisted `ProcessingJob` coordinates focused source storage, adapter, Dify, finalization, and import services. A single local worker executes CPU-heavy jobs serially and records safe-stage artifacts so retries resume without repeating completed work; the browser only creates and monitors jobs.

**Tech Stack:** Python 3.12, FastAPI, SQLAlchemy/Alembic, SQLite, MinerU 4, local Dify Workflow API, vanilla JavaScript/CSS, pytest, Node test runner

**Spec:** `docs/superpowers/specs/2026-10-03-admin-source-processing-design.md`

## Global Constraints

- The admin remains loopback-only and single-administrator; do not add user accounts or cloud storage.
- Scanned PDF jobs require one-based PDF start/end pages and a declared level in `N1`–`N5`; that declared level is authoritative.
- Store one physical source per content SHA-256, but allow separate jobs for different page ranges or levels and allow explicit reprocessing.
- Process only one local job at a time so parallel MinerU OCR does not overload the computer.
- Preserve raw source, intermediate JSON, candidate JSON, final JSON, review candidates, and scan page images outside SQLite; SQLite stores metadata and paths.
- Reuse the Dify branch’s candidate/finalization/source rules; do not create a second incompatible JSON contract.
- Do not overwrite existing reviewed cards on stable-ID collision; use the existing import conflict mechanism.
- Never return or log the complete Dify API key.
- Final learning cards remain JSON Schema 1.0; intermediate data uses ExtractionEnvelope 1.1.

## Review Focus

- A PDF upload that disconnects halfway must leave no valid `SourceFile` row and no partial file treated as reusable; Task 2 pins cleanup behavior.
- A requested page range beyond the PDF page count must fail before MinerU starts with a readable Chinese error; Task 6 pins range validation.
- Two jobs for the same PDF with overlapping but non-identical ranges must both run while an identical successful job is reused; Task 3 pins job identity.
- A Dify response containing a successful HTTP status but missing `candidate_json` must stop at `generating` and retain the intermediate artifact; Task 8 pins response validation.
- Restarting the admin while a job is marked running must convert it to retryable interruption and resume from `last_safe_stage`; Task 9 pins recovery.

---

### Task 1: Persist source-processing contracts

**Files:**
- Create: `alembic/versions/0002_source_processing_jobs.py`
- Modify: `src/omedetou_admin/models.py`
- Modify: `src/omedetou_admin/schemas.py`
- Modify: `src/omedetou_admin/repositories.py`
- Test: `tests/admin/test_processing_models.py`

**Interfaces:**
- Consumes: existing `SourceFile`, `ProcessingJob`, `JobStatus`, SQLAlchemy session factory.
- Produces: `SourceFile.media_type` replacing source-owned processing type; `ProcessingJob.document_title`, `declared_level`, `pipeline_version`, `task_key`, `result_summary`; `ProcessingRepository.find_reusable(task_key: str) -> ProcessingJob | None`; Pydantic `ProcessingJobCreate`, `ProcessingJobView`, and `ProcessingJobList`.

- [ ] **Step 1: Write the failing migration/model tests**

Test that migration metadata exposes the five new fields, migrates `SourceFile.document_type` to neutral `media_type`, that `declared_level` accepts `None` or `N1`–`N5` through the request schema, and that `find_reusable` returns only `COMPLETED` or `WAITING_REVIEW` jobs with the same task key.

- [ ] **Step 2: Run the focused tests and verify RED**

Run: `python -m pytest tests/admin/test_processing_models.py -q`

Expected: FAIL because migration `0002`, schemas, and repository method do not exist.

- [ ] **Step 3: Implement the persistence contract**

Use nullable `declared_level VARCHAR(2)`, non-null `document_title VARCHAR(512)`, `pipeline_version VARCHAR(32)`, indexed `task_key VARCHAR(64)`, and non-null JSON `result_summary` defaulting to `{}`. `SourceFile.media_type` records only the physical media kind (`application/pdf` or `application/xmind`); processing type remains on each job. Do not make `task_key` unique because explicit reprocessing must create a new row.

- [ ] **Step 4: Run migration and focused tests**

Run: `python -m pytest tests/admin/test_processing_models.py tests/admin/test_config_db.py -q`

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add alembic/versions/0002_source_processing_jobs.py src/omedetou_admin/models.py src/omedetou_admin/schemas.py src/omedetou_admin/repositories.py tests/admin/test_processing_models.py
git commit -m "feat: persist source processing jobs"
```

### Task 2: Content-addressed source storage

**Files:**
- Create: `src/omedetou_admin/source_store.py`
- Create: `tests/admin/test_source_store.py`
- Modify: `src/omedetou_admin/config.py`

**Interfaces:**
- Consumes: configured `upload_root`, upload byte limit, SQLAlchemy `SourceFile`.
- Produces: `StoredSource` dataclass and `SourceStore.save(stream: BinaryIO, filename: str, expected_media: str, max_bytes: int) -> StoredSource`; `SourceStore.path_for(source: SourceFile) -> Path`.

- [ ] **Step 1: Write failing source-store tests**

Cover SHA-256 identity, same-content/different-name reuse, same-name/different-content separation, allowed extensions (`.pdf` for both PDF types and `.xmind` for XMind), size rejection, and interrupted-stream cleanup with no reusable partial file.

- [ ] **Step 2: Verify RED**

Run: `python -m pytest tests/admin/test_source_store.py -q`

Expected: FAIL because `SourceStore` is missing.

- [ ] **Step 3: Implement atomic streaming storage**

Write to a temporary file below `upload_root`, calculate SHA-256 while streaming, fsync/close, then atomically move to `uploads/<sha256>/source.<ext>`. Return `reused=True` when the content path already exists; delete temporary data on every failure.

- [ ] **Step 4: Verify GREEN**

Run: `python -m pytest tests/admin/test_source_store.py -q`

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add src/omedetou_admin/source_store.py src/omedetou_admin/config.py tests/admin/test_source_store.py
git commit -m "feat: store uploaded sources by content hash"
```

### Task 3: Source upload and processing-job APIs

**Files:**
- Create: `src/omedetou_admin/processing_service.py`
- Create: `src/omedetou_admin/api/processing.py`
- Modify: `src/omedetou_admin/app.py`
- Test: `tests/admin/test_processing_api.py`

**Interfaces:**
- Consumes: Task 1 schemas/repository; Task 2 `SourceStore.save`.
- Produces: `ProcessingService.task_key(source_sha256: str, request: ProcessingJobCreate) -> str`; `ProcessingService.create_job(source_id: int, request: ProcessingJobCreate, reprocess: bool = False) -> tuple[ProcessingJob, bool]`; API `POST /api/sources`, `POST/GET /api/processing-jobs`, `GET /api/processing-jobs/{id}`, `POST /api/processing-jobs/{id}/retry`, and allowlisted `GET /api/processing-jobs/{id}/artifacts/{kind}`.

- [ ] **Step 1: Write failing API tests**

Assert dynamic validation: ordinary PDF permits omitted pages/level; scanned PDF requires start, end, and `N1`–`N5`; XMind rejects PDF fields. Assert same file with `1–20/N1` and `21–40/N1` creates two jobs, overlapping ranges create jobs, identical completed parameters reuse the job unless `reprocess=true`, filename traversal never controls the stored path, and artifact downloads reject arbitrary kinds or paths outside the job root.

- [ ] **Step 2: Verify RED**

Run: `python -m pytest tests/admin/test_processing_api.py -q`

Expected: FAIL with missing processing router/service.

- [ ] **Step 3: Implement request validation and task identity**

Hash canonical JSON containing source SHA-256, document type, start/end, declared level, and constant `PIPELINE_VERSION = "1.0"`. Job creation only queues records; it must not run MinerU inside the request.

- [ ] **Step 4: Verify GREEN**

Run: `python -m pytest tests/admin/test_processing_api.py -q`

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add src/omedetou_admin/processing_service.py src/omedetou_admin/api/processing.py src/omedetou_admin/app.py tests/admin/test_processing_api.py
git commit -m "feat: add source processing APIs"
```

### Task 4: “资料解析” admin page

**Files:**
- Modify: `src/omedetou_admin/static/index.html`
- Modify: `src/omedetou_admin/static/app.js`
- Modify: `src/omedetou_admin/static/components.js`
- Modify: `src/omedetou_admin/static/styles.css`
- Test: `frontend/tests/admin-ui.test.js`

**Interfaces:**
- Consumes: Task 3 APIs and job view fields.
- Produces: route `#/processing`, `renderProcessingForm(type: string)`, `renderProcessingJobs(items: ProcessingJobView[])`, and sidebar link directly below “知识卡片”.

- [ ] **Step 1: Write failing UI tests**

Assert the sidebar order, source-type selector, exact field visibility for all three types, required scan page/level controls, ordinary optional pages, XMind no page controls, file accept filters, job phase labels, retry button, and no API-key value embedded in rendered HTML.

- [ ] **Step 2: Verify RED**

Run: `node --test frontend/tests/*.test.js`

Expected: FAIL because processing components and route are absent.

- [ ] **Step 3: Implement the page and submission flow**

Upload the source first, create the job second, then poll `GET /api/processing-jobs/{id}` every two seconds only while the page is visible and the job is non-terminal. Stop polling on navigation or terminal status.

- [ ] **Step 4: Verify GREEN**

Run: `node --test frontend/tests/*.test.js`

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add src/omedetou_admin/static/index.html src/omedetou_admin/static/app.js src/omedetou_admin/static/components.js src/omedetou_admin/static/styles.css frontend/tests/admin-ui.test.js
git commit -m "feat: add source processing workspace"
```

### Task 5: Reconcile Envelope 1.1 and finalization primitives

**Files:**
- Modify: `src/omedetou_cards/envelope.py`
- Modify: `src/omedetou_cards/mineru_markdown.py`
- Modify: `src/omedetou_cards/xmind.py`
- Create: `src/omedetou_cards/candidate.py`
- Create: `src/omedetou_cards/finalize.py`
- Create: `src/omedetou_cards/workflow_models.py`
- Create: `src/omedetou_cards/scanned_context.py`
- Test: `tests/cards/test_envelope_1_1.py`
- Test: `tests/cards/test_candidate_finalize.py`
- Test: `tests/cards/test_scanned_context.py`

**Interfaces:**
- Consumes: current JSON Schema 1.0 and the tested implementations in the `dify-local` worktree.
- Produces: all adapters return `ExtractionEnvelope 1.1`; `check_candidate(raw_output: str, expected_chunk_id: str)`; `finalize_document(document: dict, candidates: list[dict], generated_at: str)`; `partition_scanned_candidate(candidate: dict, envelope: dict)`.

- [ ] **Step 1: Port the Dify branch contract tests before production code**

Bring over and adapt tests for ordinary, XMind, scanned `source_context`, candidate validation, stable ID/source generation, inferred/unresolved page behavior, and Schema 1.0 output. Tests must reference the admin branch package, not the other worktree at runtime.

- [ ] **Step 2: Verify RED**

Run: `python -m pytest tests/cards/test_envelope_1_1.py tests/cards/test_candidate_finalize.py tests/cards/test_scanned_context.py -q`

Expected: FAIL because the admin branch still emits the older envelope and lacks finalization modules.

- [ ] **Step 3: Reconcile the smallest production set from `dify-local`**

Copy behavior, not generated output. Resolve differences in favor of the approved scan contract: declared level is authoritative, `pdf_page` never enters final `source.page`, inferred pages require review, unresolved pages become review candidates, and final IDs/source displays are deterministic locally.

- [ ] **Step 4: Run all card-contract tests**

Run: `python -m pytest tests/cards -q`

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add src/omedetou_cards tests/cards
git commit -m "feat: unify extraction and finalization contracts"
```

### Task 6: Ordinary PDF and XMind source adapters

**Files:**
- Create: `src/omedetou_admin/source_adapters.py`
- Modify: `scripts/mineru/parse-file.ps1`
- Test: `tests/admin/test_source_adapters.py`
- Test: `tests/parse-file-pages.ps1`

**Interfaces:**
- Consumes: Task 2 stored source paths; Task 5 Envelope 1.1 builders; local `.venv/Scripts/mineru-kit.exe`.
- Produces: `OrdinaryPdfAdapter.prepare(job: ProcessingJob, source: Path, job_root: Path) -> Path`; `XMindAdapter.prepare(job: ProcessingJob, source: Path, job_root: Path) -> Path`; `validate_pdf_range(source: Path, start: int | None, end: int | None) -> int`.

- [ ] **Step 1: Write failing adapter tests**

Use a fake subprocess runner for MinerU argument assertions and real synthetic XMind archives for tree behavior. Cover all-pages vs selected-pages, one-based range conversion to the MinerU CLI format, page end beyond PDF count, Unicode filenames, XMind bypassing MinerU, and artifact path containment under the job root.

- [ ] **Step 2: Verify RED**

Run: `python -m pytest tests/admin/test_source_adapters.py -q`

Expected: FAIL because adapters do not exist.

- [ ] **Step 3: Implement adapters and content-based MinerU output identity**

Invoke PowerShell with an argument array, never a constructed shell string. Change MinerU output naming from source-path hash to source-content SHA-256 supplied by the job. Locate exactly one produced Markdown file or return a readable parsing error.

- [ ] **Step 4: Verify GREEN including PowerShell contract**

Run: `python -m pytest tests/admin/test_source_adapters.py -q`

Run: `powershell -ExecutionPolicy Bypass -File tests/parse-file-pages.ps1`

Expected: both PASS.

- [ ] **Step 5: Commit**

```bash
git add src/omedetou_admin/source_adapters.py scripts/mineru/parse-file.ps1 tests/admin/test_source_adapters.py tests/parse-file-pages.ps1
git commit -m "feat: prepare ordinary pdf and xmind sources"
```

### Task 7: Scanned PDF page-context adapter

**Files:**
- Create: `src/omedetou_cards/scanned_pdf.py`
- Modify: `src/omedetou_admin/source_adapters.py`
- Test: `tests/cards/test_scanned_pdf.py`
- Test: `tests/admin/test_scanned_adapter.py`

**Interfaces:**
- Consumes: Task 6 PDF range validation and MinerU runner; authoritative `ProcessingJob.declared_level`.
- Produces: `ScannedPdfAdapter.prepare(job: ProcessingJob, source: Path, job_root: Path) -> Path`; `detect_printed_pages(page_results: list[PageResult]) -> list[PageContext]`; Envelope 1.1 blocks with complete `source_context`.

- [ ] **Step 1: Write failing deterministic page tests**

Cover footer candidates at left/center/right, sequential detected values, one missing value inferred between neighbors, unresolved runs, page image references, conflicting header level warning while keeping the declared level, and real approved sample pages 79–81 producing printed pages 59–61 with page 60 inferred.

- [ ] **Step 2: Verify RED**

Run: `python -m pytest tests/cards/test_scanned_pdf.py tests/admin/test_scanned_adapter.py -q`

Expected: FAIL because scan context builder is missing.

- [ ] **Step 3: Implement scan preprocessing**

Render only the requested pages, retain page images, use MinerU OCR output and bounding boxes for footer candidates, and attach OCR evidence/status to blocks. Do not add a second OCR engine. Never infer across more than one missing page without marking it unresolved.

- [ ] **Step 4: Verify GREEN**

Run: `python -m pytest tests/cards/test_scanned_pdf.py tests/admin/test_scanned_adapter.py -q`

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add src/omedetou_cards/scanned_pdf.py src/omedetou_admin/source_adapters.py tests/cards/test_scanned_pdf.py tests/admin/test_scanned_adapter.py
git commit -m "feat: prepare scanned pdf page context"
```

### Task 8: Secure Dify integration and workflow client

**Files:**
- Create: `src/omedetou_admin/secret_store.py`
- Create: `src/omedetou_admin/dify_client.py`
- Create: `src/omedetou_admin/api/integrations.py`
- Modify: `src/omedetou_admin/app.py`
- Modify: `src/omedetou_admin/static/app.js`
- Modify: `src/omedetou_admin/static/components.js`
- Modify: `src/omedetou_admin/static/styles.css`
- Test: `tests/admin/test_dify_client.py`
- Test: `tests/admin/test_integration_api.py`
- Test: `frontend/tests/admin-ui.test.js`

**Interfaces:**
- Consumes: Envelope 1.1 artifact path and configured Dify base URL.
- Produces: `SecretStore.get_dify_key() -> str | None`, `put_dify_key(value: str) -> None`; `DifyClient.run(intermediate_path: Path, user_id: str) -> str`; `GET/PUT /api/integrations/dify` returning only `configured`, `reachable`, and masked suffix.

- [ ] **Step 1: Write failing secret and Dify-client tests**

Inject a fake protector for portable tests. Assert full keys never appear in GET responses, rendered HTML, exceptions, or captured logs; file upload occurs before `/workflows/run`; the UTF-8 JSON is uploaded with a `.txt` name and `text/plain` compatibility type; `response_mode` is `blocking`; output must contain non-empty `candidate_json`; timeouts, 401, missing output, and Dify-down errors are translated to Chinese stage errors while the intermediate file remains.

- [ ] **Step 2: Verify RED**

Run: `python -m pytest tests/admin/test_dify_client.py tests/admin/test_integration_api.py -q`

Run: `node --test frontend/tests/*.test.js`

Expected: FAIL because secret/client APIs are absent.

- [ ] **Step 3: Implement local secret abstraction and Dify calls**

On Windows use current-user DPAPI through a narrow protector class; allow `OMEDETOU_DIFY_API_KEY` to override stored data for cloud deployment. Use standard Dify file upload and workflow endpoints with `intermediate_file` as the workflow input.

- [ ] **Step 4: Verify GREEN**

Run: `python -m pytest tests/admin/test_dify_client.py tests/admin/test_integration_api.py -q`

Expected: PASS and captured logs contain no test key.

- [ ] **Step 5: Commit**

```bash
git add src/omedetou_admin/secret_store.py src/omedetou_admin/dify_client.py src/omedetou_admin/api/integrations.py src/omedetou_admin/app.py src/omedetou_admin/static/app.js src/omedetou_admin/static/components.js src/omedetou_admin/static/styles.css tests/admin/test_dify_client.py tests/admin/test_integration_api.py frontend/tests/admin-ui.test.js
git commit -m "feat: connect admin to local dify workflow"
```

### Task 9: Serial job runner, retries, and automatic import

**Files:**
- Create: `src/omedetou_admin/job_runner.py`
- Create: `src/omedetou_admin/processing_pipeline.py`
- Modify: `src/omedetou_admin/app.py`
- Modify: `src/omedetou_admin/processing_service.py`
- Modify: `src/omedetou_admin/card_service.py`
- Test: `tests/admin/test_processing_pipeline.py`
- Test: `tests/admin/test_job_recovery.py`

**Interfaces:**
- Consumes: adapters from Tasks 6–7, Dify client from Task 8, finalization primitives from Task 5, existing `CardService.import_document`.
- Produces: `ProcessingPipeline.run(job_id: int) -> None`; `JobRunner.start() -> None`, `JobRunner.stop() -> None`, `JobRunner.enqueue(job_id: int) -> None`; stage artifacts in `output/admin/jobs/<job-id>`; persisted result summary `{imported, issues, conflicts, formal_cards, review_candidates}`.

- [ ] **Step 1: Write failing pipeline tests with fake stage services**

Assert exact state sequence, one-at-a-time execution, safe-stage artifact persistence, automatic candidate/final import, stable-ID conflicts, Dify retry without parser rerun, import retry without Dify rerun, and startup recovery converting stale `PARSING/GENERATING/VALIDATING` rows into retryable `FAILED` with `last_safe_stage` retained.

- [ ] **Step 2: Verify RED**

Run: `python -m pytest tests/admin/test_processing_pipeline.py tests/admin/test_job_recovery.py -q`

Expected: FAIL because runner/pipeline do not exist.

- [ ] **Step 3: Implement stage orchestration**

Each successful stage writes its artifact atomically before updating `last_safe_stage`. A retry selects the first missing/invalid artifact after that stage. Use an in-process single worker thread with application lifespan startup/shutdown; never share SQLAlchemy sessions across threads.

- [ ] **Step 4: Verify GREEN**

Run: `python -m pytest tests/admin/test_processing_pipeline.py tests/admin/test_job_recovery.py -q`

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add src/omedetou_admin/job_runner.py src/omedetou_admin/processing_pipeline.py src/omedetou_admin/app.py src/omedetou_admin/processing_service.py src/omedetou_admin/card_service.py tests/admin/test_processing_pipeline.py tests/admin/test_job_recovery.py
git commit -m "feat: run and recover source processing jobs"
```

### Task 10: End-to-end local acceptance and operator handoff

**Files:**
- Create: `tests/admin/test_source_processing_e2e.py`
- Create: `docs/admin-source-processing-operator-guide.md`
- Modify: `README.md`
- Modify outside the worktree: `D:/02日语/おめでどう/docs/project-complete-handoff-2026-09-29.md`

**Interfaces:**
- Consumes: the complete Tasks 1–9 pipeline.
- Produces: documented local startup/configuration/retry flow and a verified small-range real scan acceptance record.

- [ ] **Step 1: Write the end-to-end test before final wiring changes**

Use synthetic ordinary PDF adapter output, XMind archive, scanned Envelope fixture, and fake Dify HTTP service to prove upload → job → final import → `/api/cards` visibility for all three types. Assert blank fields, review issues, and duplicate conflicts survive.

- [ ] **Step 2: Run the E2E test and fix only missing wiring**

Run: `python -m pytest tests/admin/test_source_processing_e2e.py -q`

Expected before wiring completion: FAIL at the first unconnected boundary; after minimal wiring: PASS.

- [ ] **Step 3: Run the full automated suite**

Run: `python -m pytest -q`

Run: `node --test frontend/tests/*.test.js`

Run: `git diff --check`

Expected: all PASS; no whitespace errors.

- [ ] **Step 4: Perform bounded real-machine smoke acceptance**

With local Dify and MinerU running, process one small ordinary sample, one XMind sample, and the approved new scan PDF pages 79–81 with declared `N2`. Confirm artifacts, eight expected scanned cards or record any intentional workflow-output change, review warnings, and database visibility. Do not process the whole book in this task.

- [ ] **Step 5: Write the operator guide and update the handoff**

Document Dify key setup, source-type fields, page numbering, same-PDF multiple ranges, status meanings, retry behavior, artifact locations, and recovery. Record actual acceptance counts and paths rather than expected claims.

- [ ] **Step 6: Commit**

```bash
git add tests/admin/test_source_processing_e2e.py docs/admin-source-processing-operator-guide.md README.md
git commit -m "docs: verify source processing workflow"
```

Update the shared handoff in the main checkout immediately after the commit; do not stage it in this feature worktree because it aggregates progress from all worktrees.
