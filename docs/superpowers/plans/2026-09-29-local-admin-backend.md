# Local Grammar Card Admin Backend Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a single-operator local admin application that imports, reviews, edits, publishes, uploads, and exports Japanese grammar cards from ordinary PDF, scanned PDF, and XMind sources.

**Architecture:** A FastAPI application serves JSON APIs and a lightweight static admin UI. SQLAlchemy repositories store immutable candidate snapshots, editable drafts, published versions, review issues, source files, and processing jobs in SQLite; adapters isolate storage and parsing so PostgreSQL, object storage, and remote workers can replace local infrastructure later. The learner endpoint reads only published versions, while existing Grammar Card JSON 1.0 remains the import/export contract.

**Tech Stack:** Python 3.12, FastAPI, Uvicorn, SQLAlchemy 2, Alembic, SQLite, Pydantic 2, vanilla HTML/CSS/JavaScript, Node.js built-in test runner, pytest, HTTPX.

**Spec:** `docs/superpowers/specs/2026-09-29-local-admin-backend-design.md`

## Global Constraints

- The first release is single-operator and local-only; bind to `127.0.0.1` and do not add authentication.
- Grammar Card JSON 1.0 in `schemas/grammar-card-v1.schema.json` remains the only public card contract.
- Original uploads and original model candidates are immutable.
- Saving a draft never changes the learner-facing published version.
- Cards with unresolved blocking issues cannot be published.
- Scan uploads accept one-based PDF page ranges only; N level and printed page are inferred per page/card.
- Runtime databases, uploads, generated files, backups, logs, source documents, and secrets remain Git-ignored.
- The admin UI must identify state with text and icon as well as color.
- Each completed milestone updates `docs/project-complete-handoff-2026-09-29.md` with branch, HEAD, files, verification, merge state, remaining work, and risks.

## Review Focus

- A structurally valid candidate with missing scan level or printed page must import into `has_issues`, retain a useful issue, and remain unpublishable.
- Editing a published card must preserve the previous learner-visible version until the edited draft is explicitly republished.
- Importing a stable ID that already exists must create a conflict/diff record and never silently overwrite the draft or published version.
- Malicious filenames, unsupported extensions, reversed/out-of-range scan pages, and paths outside managed storage must be rejected before any subprocess starts.
- A failed or interrupted parser/model stage must persist its stage and error, and retry must resume from the last safe boundary without duplicating cards.

---

## Planned File Structure

```text
src/omedetou_admin/
  app.py                 FastAPI application factory and static mounting
  config.py              typed local settings and managed paths
  db.py                  SQLAlchemy engine/session lifecycle
  models.py              database tables and enums
  schemas.py             API request/response models
  repositories.py        card, version, issue, source, and job persistence
  card_service.py         import, draft, publish, archive, restore, conflict rules
  export_service.py       JSON 1.0 and backup construction
  storage.py              safe local upload/backup storage boundary
  jobs.py                 persisted job state machine and runner
  pipeline.py             three-source orchestration interface
  adapters/
    mineru.py             PowerShell MinerU adapter
    xmind.py              existing XMind adapter wrapper
    dify.py               Dify workflow HTTP adapter
  api/
    dashboard.py          aggregate counts
    cards.py              admin card routes
    imports.py            JSON import routes
    uploads.py            upload and job routes
    exports.py            JSON/backup routes
    learning.py           published-only learner routes
  static/
    index.html            admin shell
    styles.css            responsive accessible visual system
    api.js                HTTP client and error normalization
    app.js                routing and page orchestration
    components.js         status badges, cards, forms, issue editor
alembic/
  env.py
  versions/0001_admin_initial.py
alembic.ini
scripts/admin/start-admin.ps1
tests/admin/
  conftest.py
  test_config_db.py
  test_import_versions.py
  test_cards_api.py
  test_upload_jobs.py
  test_exports_backup.py
  test_pipeline.py
frontend/tests/admin-ui.test.js
```

## Task 1: Application, configuration, and database foundation

**Files:**
- Modify: `pyproject.toml`
- Modify: `.gitignore`
- Create: `src/omedetou_admin/__init__.py`
- Create: `src/omedetou_admin/app.py`
- Create: `src/omedetou_admin/config.py`
- Create: `src/omedetou_admin/db.py`
- Create: `src/omedetou_admin/models.py`
- Create: `alembic.ini`
- Create: `alembic/env.py`
- Create: `alembic/versions/0001_admin_initial.py`
- Create: `tests/admin/conftest.py`
- Create: `tests/admin/test_config_db.py`

**Interfaces:**
- Produces: `Settings.from_env(project_root: Path | None = None) -> Settings`
- Produces: `create_engine_for(settings: Settings) -> Engine`
- Produces: `session_factory(engine: Engine) -> sessionmaker[Session]`
- Produces: `create_app(settings: Settings | None = None) -> FastAPI`
- Produces tables/enums for `SourceFile`, `Card`, `CardVersion`, `ReviewIssue`, `ImportConflict`, and `ProcessingJob`.

- [ ] **Step 1: Write failing configuration, migration, and health tests**

Assert that runtime paths resolve under a temporary managed root, the SQLite database can be migrated to revision `0001`, every required table exists, and `GET /api/health` returns `{"status": "ok"}`.

- [ ] **Step 2: Run the foundation tests and verify failure**

Run: `python -m pytest tests/admin/test_config_db.py -q`

Expected: FAIL because `omedetou_admin` and the migration do not exist.

- [ ] **Step 3: Add pinned runtime/dev dependencies and application configuration**

Add FastAPI, Uvicorn, SQLAlchemy, Alembic, python-multipart, HTTPX, and pytest-compatible dev dependencies. Implement settings for database URL, runtime root, upload root, generated root, backup root, Dify base URL/key, and request size limit; defaults must live under `data/admin/` or `output/admin/`.

- [ ] **Step 4: Implement models, engine/session lifecycle, migration, and health route**

Model exact workflow states `pending_review`, `has_issues`, `edited_pending_confirmation`, `published`, `archived`, and `processing_failed`; job states `queued`, `parsing`, `generating`, `validating`, `waiting_review`, `completed`, and `failed`. Store JSON payloads as SQLAlchemy JSON columns so SQLite works now and PostgreSQL remains viable.

- [ ] **Step 5: Run the foundation tests**

Run: `python -m pytest tests/admin/test_config_db.py -q`

Expected: PASS.

- [ ] **Step 6: Commit the database foundation**

```powershell
git add pyproject.toml .gitignore src/omedetou_admin alembic.ini alembic tests/admin/conftest.py tests/admin/test_config_db.py
git commit -m "feat: add admin service database foundation"
```

## Task 2: Import, issue classification, versioning, and conflicts

**Files:**
- Create: `src/omedetou_admin/schemas.py`
- Create: `src/omedetou_admin/repositories.py`
- Create: `src/omedetou_admin/card_service.py`
- Create: `src/omedetou_admin/api/imports.py`
- Create: `tests/admin/test_import_versions.py`

**Interfaces:**
- Consumes: SQLAlchemy session and existing `omedetou_cards.schema.validate_document`.
- Produces: `CardService.import_document(document: dict, *, filename: str, allow_candidate: bool) -> ImportResult`
- Produces: `CardService.save_draft(card_id: str, payload: dict, expected_version: int) -> CardDetail`
- Produces: `CardService.publish(card_id: str) -> CardDetail`
- Produces: `CardService.restore_version(card_id: str, version: int) -> CardDetail`
- Produces: `POST /api/imports/json` accepting multipart JSON and `allow_candidate`.

- [ ] **Step 1: Write failing tests for valid imports, incomplete candidates, versions, and duplicates**

Use `tests/cards/fixtures/valid-multi-usage.json` plus a scan candidate missing `level` and `page`. Assert valid cards enter `pending_review`, incomplete candidates enter `has_issues` with `level_missing` and `printed_page_missing`, every import stores an immutable original snapshot, draft saves append versions, and duplicate stable IDs create `ImportConflict` without overwriting.

- [ ] **Step 2: Run the import/version tests and verify failure**

Run: `python -m pytest tests/admin/test_import_versions.py -q`

Expected: FAIL because the service and repositories do not exist.

- [ ] **Step 3: Implement API schemas and repositories**

Define typed card summary/detail, issue, version, conflict, import result, and validation error bodies. Repository methods must use explicit transactions and optimistic version numbers.

- [ ] **Step 4: Implement import and workflow rules**

Strict imports call JSON 1.0 validation. Candidate imports collect validation errors, normalize them into issue codes, and preserve the candidate without falsely marking it valid. Editing a published card creates `edited_pending_confirmation`; publishing copies the current draft payload into a new published version only when blocking issues are resolved.

- [ ] **Step 5: Implement the JSON import endpoint**

Reject non-JSON files, malformed JSON, oversized requests, and candidate imports when `allow_candidate=false`. Return card counts, issue counts, and conflicts.

- [ ] **Step 6: Run import/version tests and the existing card tests**

Run: `python -m pytest tests/admin/test_import_versions.py tests/cards -q`

Expected: PASS.

- [ ] **Step 7: Commit import and versioning**

```powershell
git add src/omedetou_admin tests/admin/test_import_versions.py
git commit -m "feat: import and version grammar cards"
```

## Task 3: Card, dashboard, review, and learner APIs

**Files:**
- Create: `src/omedetou_admin/api/__init__.py`
- Create: `src/omedetou_admin/api/dashboard.py`
- Create: `src/omedetou_admin/api/cards.py`
- Create: `src/omedetou_admin/api/learning.py`
- Create: `tests/admin/test_cards_api.py`
- Modify: `src/omedetou_admin/app.py`

**Interfaces:**
- Consumes: `CardService` and response schemas from Task 2.
- Produces: `GET /api/dashboard`.
- Produces: paginated `GET /api/cards` filters `document_type`, `workflow_status`, `issue_type`, `source_file_id`, `volume`, `lesson`, `level`, `printed_page`, and `q`.
- Produces: `GET /api/cards/{id}`, `PUT /api/cards/{id}/draft`, `POST /api/cards/{id}/publish`, `/archive`, `/restore`, version listing/restoration, and issue resolution routes.
- Produces: `GET /api/learning/cards` returning only published JSON 1.0 card payloads.

- [ ] **Step 1: Write failing API contract tests**

Assert combined filters, stable pagination order, dashboard counts, draft validation, optimistic concurrency conflict (`409`), publish blocking (`409` with unresolved issues), archive/restore behavior, history retention, and published-only learner results.

- [ ] **Step 2: Run API tests and verify failure**

Run: `python -m pytest tests/admin/test_cards_api.py -q`

Expected: FAIL because routes do not exist.

- [ ] **Step 3: Implement card query and dashboard routes**

Use page/page-size pagination with a maximum page size of 100 and deterministic ordering by `updated_at DESC, card_id ASC`. Return filter counts required by the dashboard.

- [ ] **Step 4: Implement draft, issue, publish, archive, restore, and version routes**

Validate each draft as a single-card JSON 1.0 document using its source document metadata. Reject direct stable-ID changes. Version restore creates a new draft version rather than deleting history.

- [ ] **Step 5: Implement the learner route**

Return only published versions and exclude archived or later unconfirmed drafts. Preserve Grammar Card JSON 1.0 field names exactly.

- [ ] **Step 6: Run API and schema tests**

Run: `python -m pytest tests/admin/test_cards_api.py tests/cards/test_schema.py -q`

Expected: PASS.

- [ ] **Step 7: Commit the review API**

```powershell
git add src/omedetou_admin tests/admin/test_cards_api.py
git commit -m "feat: add card review and publishing API"
```

## Task 4: Local admin interface

**Files:**
- Create: `src/omedetou_admin/static/index.html`
- Create: `src/omedetou_admin/static/styles.css`
- Create: `src/omedetou_admin/static/api.js`
- Create: `src/omedetou_admin/static/components.js`
- Create: `src/omedetou_admin/static/app.js`
- Create: `frontend/tests/admin-ui.test.js`
- Modify: `src/omedetou_admin/app.py`

**Interfaces:**
- Consumes: dashboard and card APIs from Task 3.
- Produces: hash routes `#/dashboard`, `#/cards`, `#/cards/{id}`, `#/upload`, and `#/jobs`.
- Produces: `statusBadge(status)`, `cardEditor(card)`, `issueList(issues)`, and `serializeCardForm(form) -> object`.

- [ ] **Step 1: Write failing static UI contract tests**

Use Node's built-in test runner to assert every workflow state has Chinese text plus a non-color icon, required filters and fields exist, issue resolution and publish buttons are distinguishable, scan upload uses PDF start/end labels, and the responsive stylesheet retains usable controls at 390 px and desktop widths.

- [ ] **Step 2: Run UI tests and verify failure**

Run: `node --test frontend/tests/admin-ui.test.js`

Expected: FAIL because the admin UI does not exist.

- [ ] **Step 3: Implement the admin shell, navigation, dashboard, and card list**

Use semantic HTML and CSS tokens. Provide persistent source/status filters, search, pagination, loading/empty/error states, and visible state text/icons. Avoid a build-time frontend toolchain for this local first release.

- [ ] **Step 4: Implement the card review/editor screen**

Render all variants and usages; allow adding/removing/reordering usages and collocations; show source, original candidate, draft, published version, unresolved issues, and history without hiding data behind raw JSON editing. Require an explicit publish action after save.

- [ ] **Step 5: Mount static assets and add API error handling**

The FastAPI root serves the admin shell. Normalize validation, conflict, server, and network errors into actionable Chinese messages without discarding server details.

- [ ] **Step 6: Run UI and API tests**

Run: `node --test frontend/tests/admin-ui.test.js`

Run: `python -m pytest tests/admin/test_cards_api.py -q`

Expected: PASS.

- [ ] **Step 7: Commit the admin interface**

```powershell
git add src/omedetou_admin/static src/omedetou_admin/app.py frontend/tests/admin-ui.test.js
git commit -m "feat: add local grammar card admin interface"
```

## Task 5: Safe upload storage and persisted processing jobs

**Files:**
- Create: `src/omedetou_admin/storage.py`
- Create: `src/omedetou_admin/jobs.py`
- Create: `src/omedetou_admin/api/uploads.py`
- Create: `tests/admin/test_upload_jobs.py`
- Modify: `src/omedetou_admin/app.py`
- Modify: `src/omedetou_admin/static/app.js`
- Modify: `src/omedetou_admin/static/components.js`

**Interfaces:**
- Produces: `LocalStorage.save_upload(stream, filename: str, document_type: str) -> StoredUpload`.
- Produces: `JobRunner.enqueue(source_file_id: int, document_type: str, pdf_start: int | None, pdf_end: int | None) -> ProcessingJob`.
- Produces: `POST /api/uploads`, `GET /api/jobs`, `GET /api/jobs/{id}`, and `POST /api/jobs/{id}/retry`.

- [ ] **Step 1: Write failing upload and job-state tests**

Assert extension/signature matching, sanitized stored names, SHA-256 deduplication, managed-root containment, maximum size enforcement, one-based inclusive scan ranges, rejection of ranges on non-scan uploads, persisted state transitions, failure stage/error storage, and idempotent retry.

- [ ] **Step 2: Run upload/job tests and verify failure**

Run: `python -m pytest tests/admin/test_upload_jobs.py -q`

Expected: FAIL because storage and job services do not exist.

- [ ] **Step 3: Implement local storage and upload validation**

Accept `.pdf` for both PDF types and `.xmind` for XMind, verify magic bytes/ZIP structure, stream to a temporary file under the managed root, hash while writing, and atomically move only after validation.

- [ ] **Step 4: Implement persisted job transitions and retry rules**

The initial runner may execute one local job at a time, but all state lives in the database. Retry restarts at the last safe completed artifact and never creates duplicate source/card rows.

- [ ] **Step 5: Implement upload/job routes and screens**

The upload screen requires an explicit source type. Scan mode displays PDF start/end fields labeled as WPS/PDF reader pages and never requests N level or printed page. Job screens show stage, timestamps, error summary, and retry action.

- [ ] **Step 6: Run upload/job and UI tests**

Run: `python -m pytest tests/admin/test_upload_jobs.py -q`

Run: `node --test frontend/tests/admin-ui.test.js`

Expected: PASS.

- [ ] **Step 7: Commit upload and jobs**

```powershell
git add src/omedetou_admin tests/admin/test_upload_jobs.py frontend/tests/admin-ui.test.js
git commit -m "feat: add safe uploads and processing jobs"
```

## Task 6: Three-source parsing and Dify pipeline

**Files:**
- Create: `src/omedetou_admin/pipeline.py`
- Create: `src/omedetou_admin/adapters/__init__.py`
- Create: `src/omedetou_admin/adapters/mineru.py`
- Create: `src/omedetou_admin/adapters/xmind.py`
- Create: `src/omedetou_admin/adapters/dify.py`
- Create: `tests/admin/test_pipeline.py`
- Modify: `src/omedetou_admin/jobs.py`
- Modify: `src/omedetou_admin/config.py`

**Interfaces:**
- Produces: `ParserAdapter.parse(upload: StoredUpload, job: ProcessingJob) -> IntermediateArtifact`.
- Produces: `DifyAdapter.generate(envelope: dict, *, job_id: int) -> dict`.
- Produces: `Pipeline.run(job_id: int) -> ImportResult`.
- Consumes: `scripts/mineru/parse-file.ps1`, `omedetou_cards.xmind.prepare_xmind`, the configured Dify Workflow API, and `CardService.import_document`.

- [ ] **Step 1: Write failing adapter and orchestration tests with fakes**

Assert ordinary PDF uses MinerU text mode, scan PDF passes the exact inclusive PDF range and OCR mode, XMind bypasses MinerU, Dify receives the unified envelope, raw output is saved before cleanup, candidate validation produces issues rather than data loss, cross-level/per-page metadata is retained, and stage failures persist correctly.

- [ ] **Step 2: Run pipeline tests and verify failure**

Run: `python -m pytest tests/admin/test_pipeline.py -q`

Expected: FAIL because adapters do not exist.

- [ ] **Step 3: Implement MinerU and XMind adapters**

Invoke PowerShell with an argument array and no shell interpolation. Resolve generated Markdown within the job-owned output directory, then call existing intermediate-envelope code. For scan jobs persist one-based `pdf_page` provenance alongside inferred `printed_page` and `level` metadata; missing inference becomes a blocking issue.

- [ ] **Step 4: Implement the Dify Workflow API adapter**

Read base URL and secret from settings, use bounded connect/read timeouts, send the intermediate JSON using the workflow's configured input key, reject missing/ambiguous outputs, and store the complete raw response in the managed generated directory. Never log the API key.

- [ ] **Step 5: Implement pipeline orchestration**

Advance persisted states only after each artifact is durable. Normalize/finalize the candidate using the versioned workflow cleanup code available in the Dify branch, then call candidate import. If those Dify-branch changes are still unmerged at execution time, port only the tested finalization interface required here and record the source commit in the handoff.

- [ ] **Step 6: Run pipeline tests plus MinerU/XMind regressions**

Run: `python -m pytest tests/admin/test_pipeline.py tests/cards/test_mineru_markdown.py tests/cards/test_xmind.py -q`

Expected: PASS.

- [ ] **Step 7: Commit pipeline integration**

```powershell
git add src/omedetou_admin tests/admin/test_pipeline.py
git commit -m "feat: connect admin uploads to extraction pipeline"
```

## Task 7: Exports, backups, startup, and milestone verification

**Files:**
- Create: `src/omedetou_admin/export_service.py`
- Create: `src/omedetou_admin/api/exports.py`
- Create: `scripts/admin/start-admin.ps1`
- Create: `infra/admin/env.example`
- Create: `tests/admin/test_exports_backup.py`
- Modify: `src/omedetou_admin/app.py`
- Modify: `README.md`
- Modify: `docs/project-complete-handoff-2026-09-29.md`

**Interfaces:**
- Produces: `ExportService.export_cards(filters: CardFilters) -> dict`.
- Produces: `ExportService.create_backup() -> Path`.
- Produces: `GET /api/exports/cards` and `POST /api/exports/backup`.
- Produces: `scripts/admin/start-admin.ps1` that migrates, starts on `127.0.0.1`, verifies health, and opens the browser.

- [ ] **Step 1: Write failing export and backup tests**

Assert all exported documents pass JSON 1.0 validation, only published/non-archived cards enter formal exports, source/status filters work, issue mappings are correct for candidate preview exports, backups include database plus manifests/history/job metadata but exclude source textbook bytes and secrets, and backup filenames cannot escape the managed directory.

- [ ] **Step 2: Run export/backup tests and verify failure**

Run: `python -m pytest tests/admin/test_exports_backup.py -q`

Expected: FAIL because export service and routes do not exist.

- [ ] **Step 3: Implement exports and atomic backups**

Group formal exports into valid top-level JSON 1.0 documents. Use SQLite's backup API for a consistent database copy and write a manifest with schema/app versions and referenced source hashes.

- [ ] **Step 4: Implement the local startup script and environment template**

Validate Python/venv and required ports, run Alembic migrations, launch Uvicorn hidden on `127.0.0.1`, poll `/api/health`, then open the admin URL. Do not embed secrets.

- [ ] **Step 5: Import the three existing real sample classes and perform manual acceptance**

Use final ordinary PDF and XMind JSON plus the scan candidate under `D:\02日语\おめでどう\output\cards\final`. Confirm source/status filtering, scan blocking issues, editing, publish isolation, learner API changes after publish, archive exclusion, and re-exported JSON validation. Do not commit these runtime files.

- [ ] **Step 6: Run complete automated verification**

Run: `python -m pytest tests/cards tests/admin -q`

Run: `node --test frontend/tests/admin-ui.test.js`

Run: `git diff --check`

Expected: all tests PASS and diff check emits no errors.

- [ ] **Step 7: Update documentation and the complete handoff**

Document setup, startup, runtime paths, Dify configuration, importing current samples, backup/restore, verification results, branch/HEAD/merge status, known risks, and the exact state of integration with the Dify and mobile frontend worktrees.

- [ ] **Step 8: Commit release plumbing and documentation**

```powershell
git add src/omedetou_admin scripts/admin infra/admin tests/admin/test_exports_backup.py README.md docs/project-complete-handoff-2026-09-29.md
git commit -m "feat: complete local grammar card admin workflow"
```

## Final Review Gate

- [ ] Run the full test commands from Task 7 and capture exact counts.
- [ ] Inspect `git status --short` and keep unrelated worktree changes untouched.
- [ ] Confirm no database, upload, output, source document, model cache, backup, or secret is tracked.
- [ ] Verify the admin binds only to `127.0.0.1`.
- [ ] Verify the learner API never returns an unconfirmed draft.
- [ ] Verify the scan upload form asks only for PDF reader pages, not N level or printed page.
- [ ] Update the complete handoff with final evidence before claiming completion.
