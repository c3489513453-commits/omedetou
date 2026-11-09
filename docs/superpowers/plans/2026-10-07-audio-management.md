# Audio Management Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a reviewed local-AivisSpeech audio pipeline in the admin, expose only published audio through the learning API, and play it safely in the mobile grammar cards.

**Architecture:** Audio versions and generation jobs live in dedicated SQLAlchemy tables and filesystem roots, separate from Grammar Card payloads. A single background worker calls AivisSpeech over HTTP, validates WAV, transcodes MP3, and preserves the last published version until a reviewed replacement is published; the learning API projects published metadata and the frontend delegates playback to one standalone player.

**Tech Stack:** Python 3.12, FastAPI, SQLAlchemy, Alembic, SQLite, httpx, ffmpeg subprocess, vanilla JavaScript, Node test runner, pytest.

**Spec:** `docs/superpowers/specs/2026-10-07-audio-management-design.md`

## Global Constraints

- Voice is AivisSpeech Engine 1.2.0 `にせ / Normal`, model UUID `6d11c6c2-f4a4-4435-887e-23dd60f8b8dd`, style ID `1937616896`.
- Title input is `published_payload.content.reading` at speed 0.9; example input is `example.ja` at speed 1.0; pitch is 0.0.
- Adapt structure symbols only in the TTS input layer; never rewrite Reading or example source fields.
- Audio binaries, model weights, runtime environments, and local databases remain Git-ignored.
- The admin never imports a TTS model and never calls a cloud TTS service.
- Missing or failed audio never blocks card publication or crashes the learning UI.
- Preserve the currently published audio until an approved replacement is atomically published.
- Preserve the uncommitted admin static-version changes currently present in the main checkout when integrating overlapping files.

## Review Focus

- A card is republished with fewer usages: removed usage assets become stale/archived and are never projected.
- Two generate requests target the same fingerprint: only one asset version/job item is created and both requests remain safe.
- A malicious or corrupt database relative path attempts to escape the audio root: every read/write is rejected.
- The server restarts while an item is generating: it becomes retryable failure without exposing a partial file.
- A stale frontend audio event arrives after another clip started: it cannot clear or corrupt the new clip's playing state.

---

### Task 1: Audio persistence and published-card synchronization

**Files:**
- Create: `alembic/versions/0006_audio_assets.py`（整合时由原计划的 `0005` 顺延，以避开接续练习迁移）
- Modify: `src/omedetou_admin/models.py`
- Create: `src/omedetou_admin/audio_assets.py`
- Modify: `src/omedetou_admin/card_service.py`
- Test: `tests/admin/test_audio_assets.py`

**Interfaces:**
- Produces: `AudioAssetStatus`, `AudioJobStatus`, `AudioAsset`, `AudioJob`, `AudioJobItem`; `adapt_title_text(source: str) -> str`; `sync_published_audio_assets(session: Session, card: Card, preset: AudioPreset) -> list[AudioAsset]`; `fingerprint_audio_input(...) -> str`.
- Consumes: existing `CardService.publish()` and `Card.published_payload`.

- [ ] Write failing migration/model tests for all tables, constraints, immutable version rows, one published version per slot, title/example source selection, structure-symbol adaptation, fewer-usage staleness, and Chinese-only edits preserving fingerprints.
- [ ] Run `python -m pytest tests/admin/test_audio_assets.py -q`; expect failures because audio models and synchronization do not exist.
- [ ] Implement the migration, enums/models, preset value object, text adaptation, fingerprints, and idempotent synchronization; call synchronization after successful card publication.
- [ ] Re-run the focused tests; expect all pass.
- [ ] Commit with `feat: add audio asset persistence`.

### Task 2: Safe storage, AivisSpeech adapter, and serial job execution

**Files:**
- Modify: `src/omedetou_admin/config.py`
- Create: `src/omedetou_admin/tts_engine.py`
- Create: `src/omedetou_admin/audio_storage.py`
- Create: `src/omedetou_admin/audio_jobs.py`
- Modify: `src/omedetou_admin/app.py`
- Test: `tests/admin/test_tts_engine.py`
- Test: `tests/admin/test_audio_jobs.py`

**Interfaces:**
- Consumes: Task 1 models, fingerprints, and `AudioPreset`.
- Produces: `AivisSpeechEngine.health()`, `AivisSpeechEngine.synthesize(text, style_id, speed, pitch) -> bytes`; `AudioStorage.store(asset_id, fingerprint, wav_bytes) -> StoredAudio`; `AudioJobService.create_job(...)`, `cancel_job(...)`, `recover_interrupted()`; `AudioJobRunner.start()/stop()/enqueue(job_id)`.

- [ ] Write failing tests using a fake engine and fake transcoder for health errors, exact Aivis parameters, valid WAV, invalid WAV, atomic storage, MP3 failure cleanup, path traversal, two automatic retries, non-retryable failures, partial batch success, duplicate requests, cancellation, and restart recovery.
- [ ] Run the two focused test modules; expect missing-module failures.
- [ ] Add settings for audio root, engine URL, ffmpeg path and preset; implement HTTP adapter, root-confined atomic storage, injected transcoder, job service, and one serial worker wired into app lifespan.
- [ ] Re-run focused tests; expect all pass.
- [ ] Commit with `feat: generate reviewed audio assets`.

### Task 3: Admin audio APIs and protected media delivery

**Files:**
- Create: `src/omedetou_admin/api/audio.py`
- Modify: `src/omedetou_admin/app.py`
- Modify: `src/omedetou_admin/schemas.py`
- Test: `tests/admin/test_audio_api.py`

**Interfaces:**
- Consumes: Task 2 service/runner/storage interfaces.
- Produces: list/detail APIs; asset/card/batch generation; job detail/cancel/retry; override save; approve/reject/publish/rollback; admin preview; `GET /api/audio/public/{asset_id}`.

- [ ] Write failing API tests for filtering, pagination, generation scopes, optimistic version conflict, illegal state transitions, retry/cancel, override invalidation, approve/publish/rollback, unpublished preview authorization boundary, published-only public delivery, traversal/corrupt paths, and missing engine diagnostics.
- [ ] Run `python -m pytest tests/admin/test_audio_api.py -q`; expect route failures.
- [ ] Implement request schemas, routes, state validation, Chinese error messages, range-capable `FileResponse`, and router registration.
- [ ] Re-run focused tests; expect all pass.
- [ ] Commit with `feat: expose audio management APIs`.

### Task 4: Admin audio management page

**Files:**
- Modify: `src/omedetou_admin/static/index.html`
- Modify: `src/omedetou_admin/static/app.js`
- Modify: `src/omedetou_admin/static/api.js`
- Modify: `src/omedetou_admin/static/styles.css`
- Test: `frontend/tests/admin-audio-ui.test.js`

**Interfaces:**
- Consumes: Task 3 admin APIs.
- Produces: `#/audio` route with status/batch/card filters, grouped asset rows, generation actions, progress, override editing, preview, approval, rejection, publication, retry and rollback.

- [ ] First copy the main checkout's pending static-version changes for overlapping admin files into this worktree and record the exact diff; write failing Node contract tests for navigation, status labels, actions, safe escaping, audio controls, progress/error rendering, and no auto-generation during upload.
- [ ] Run the focused Node test; expect failures because the audio page is absent.
- [ ] Implement the smallest route, API helpers, rendering, event binding, polling only while jobs are active, and responsive styles without refactoring unrelated admin screens.
- [ ] Re-run the focused Node test and existing `frontend/tests/admin-ui.test.js`; expect all pass.
- [ ] Commit with `feat: add admin audio management page`.

### Task 5: Learning API audio projection

**Files:**
- Modify: `src/omedetou_admin/api/learning.py`
- Modify: `docs/backend/contracts/learning-api.md`
- Test: `tests/admin/test_learning_audio_api.py`

**Interfaces:**
- Consumes: Task 1 published asset rows and Task 3 public media endpoint.
- Produces: optional `card.audio.title` and `usage.example.audio` objects with `url`, `sha256`, `mime_type` while preserving Schema 1.2 card content.

- [ ] Write failing tests for title/usage mapping, published-only projection, stale/rejected omission, missing asset compatibility, fewer-usage omission, stable URL, and a corrupt path never leaking.
- [ ] Run the focused test; expect missing audio metadata.
- [ ] Implement projection as response-only deep copies, leaving `published_payload` unchanged; update the contract.
- [ ] Re-run focused and existing learning API tests; expect all pass.
- [ ] Commit with `feat: project published audio to learning API`.

### Task 6: Mobile pre-generated audio player

**Files:**
- Create: `frontend/lib/audio-player.js`
- Modify: `frontend/lib/card-model.js`
- Modify: `frontend/components/grammar-card.js`
- Modify: `frontend/app.js`
- Modify: `frontend/styles/app.css`
- Test: `frontend/tests/audio-player.test.js`
- Modify: `frontend/tests/card-model.test.js`
- Modify: `frontend/tests/grammar-card.test.js`
- Modify: `frontend/tests/navigation.test.js`

**Interfaces:**
- Consumes: Task 5 optional audio metadata.
- Produces: `createAudioPlayer({ createAudio, onStateChange })` with `toggle(key, url)`, `stop()`, `dispose()`; enabled card buttons carrying asset key/URL and visible playing state.

- [ ] Write failing Node tests for metadata normalization, title/example URL use, missing-audio disabled state, play-on-click, single playback, repeat-click stop, another-button replacement, end/error recovery, stale event isolation, card/usage/page-leave stop, and rejected play promise safety.
- [ ] Run focused frontend tests; expect missing-player/render failures.
- [ ] Implement the standalone player, normalized immutable metadata, component intent attributes, app event delegation/cleanup, and restrained active styling.
- [ ] Re-run focused tests and the complete frontend Node suite; expect all pass.
- [ ] Commit with `feat: play published grammar audio`.

### Task 7: Integrated verification, operations, and handoff

**Files:**
- Create: `docs/backend/handoffs/audio-management.md`
- Create: `docs/frontend/handoffs/pre-generated-audio.md`
- Modify: `docs/backend/integration-status.md`
- Modify: `docs/tts/design.md`
- Modify: `docs/tts/model-evaluation.md`
- Modify: `docs/project-complete-handoff-2026-09-29.md`
- Modify: `.gitignore`
- Test: `tests/admin/test_audio_e2e.py`

**Interfaces:**
- Consumes: Tasks 1–6 complete workflow.
- Produces: one fake-engine end-to-end proof and operator instructions for starting AivisSpeech, checking ffmpeg, generating, reviewing, publishing, serving the LAN frontend, and iPhone Safari acceptance.

- [ ] Write a failing E2E test for publish card → pending assets → batch generate with fake engine/transcoder → approve/publish → learning projection → media bytes, including one failed item retry.
- [ ] Run the focused E2E test; expect failure until all integration wiring is complete.
- [ ] Complete wiring and docs; verify ignore rules cover `data/audio`, model/runtime files and trial output; do not claim iPhone verification until the user performs it.
- [ ] Run the full Python suite and full frontend Node suite; expect zero failures.
- [ ] Commit with `docs: hand off pre-generated audio workflow`.

## Final Review and Acceptance

- Produce an executing-plans ledger with every RED→GREEN result and ruling.
- Run a fresh whole-branch code review focused on concurrency, path safety, state transitions, old-client compatibility and stale audio events.
- Fix Critical/Important findings in one TDD pass, rerun both complete suites, and report deferred minors.
- Start the real AivisSpeech engine, generate and publish at least one multi-usage card, then provide the same-Wi-Fi iPhone Safari URL. Record device/browser, selected voice, title/example playback, repeat-stop and card-switch behavior; keep status `ready_for_integration` until the user explicitly authorizes integration.
