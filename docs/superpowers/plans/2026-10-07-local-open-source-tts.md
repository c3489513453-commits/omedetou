# Local Open-source TTS and Pre-generated Audio Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Evaluate and select a license-safe local Japanese voice, then add reviewed pre-generated title and example audio to the existing backend, learning API, and card UI.

**Architecture:** Keep synthesis in an isolated local worker and represent generated files as versioned audio assets outside Grammar Card content. Only reviewed, published assets reach the learning API; the card UI uses a source-agnostic playback controller so device TTS remains an optional fallback.

**Tech Stack:** Python 3.12 worker environment, SQLite/SQLAlchemy, FastAPI, JavaScript, Node test runner, pytest, AivisSpeech/AIVM, Style-Bert-VITS2, VOICEVOX, WAV and AAC/M4A or MP3.

**Spec:** `docs/tts/design.md`

## Global Constraints

- Pronunciation accuracy is the primary model-selection criterion and an uncorrectable pronunciation error is disqualifying.
- Do not install TTS packages into `.venv` or `.venv-admin`.
- Do not commit model weights, generated samples, or production audio to Git.
- Do not modify Grammar Card Schema, SQLite, learning API, or frontend playback until model evaluation is approved.
- Treat framework and voice-model licenses independently and require explicit generated-audio redistribution rights.
- Preserve the currently published audio until a replacement asset is reviewed and published.
- The branch may become `ready_for_integration`; it must not self-declare `integrated` or merge to `main`.

## Review Focus

- Japanese pitch/accent and polyphonic kanji must be assessed by listening, not only by reading generated kana.
- A model with unclear commercial or generated-audio distribution rights must remain ineligible even if it sounds best.
- Text adaptation must not mutate `content.reading`, `example.ja`, or `example.reading`.
- A card text or voice-config change must invalidate only affected assets; Chinese-only edits must not.
- Missing, corrupt, or unpublished audio must never break the learning card.

---

### Task 1: Reproducible Model Evaluation

**Files:**
- Create: `tools/tts/README.md`
- Create: `tools/tts/evaluation_manifest.schema.json`
- Create: `tools/tts/prepare_trial.py`
- Create: `tests/tts/test_prepare_trial.py`
- Modify: `.gitignore`
- Modify: `docs/tts/model-evaluation.md`

**Interfaces:**
- Consumes: fixed samples and eligibility rules from `docs/tts/model-evaluation.md`
- Produces: `prepare_trial(config_path: Path, output_dir: Path) -> Path` returning a validated trial manifest path

- [ ] Write failing tests for fixed sample identity, title symbol adaptation, candidate metadata, license eligibility, content/config hashes, and refusal to write inside tracked asset paths.
- [ ] Run `pytest tests/tts/test_prepare_trial.py -q` and verify the failures are caused by the missing trial preparation module.
- [ ] Implement the manifest schema and preparation command without importing any TTS engine.
- [ ] Run the targeted tests and `pytest tests -q`; require all project tests to pass.
- [ ] Create isolated candidate environments, verify CUDA/CPU modes, and record exact installation commands without modifying project environments.
- [ ] Generate the same sample set with eligible AivisSpeech/AIVM, Style-Bert-VITS2, and VOICEVOX candidates.
- [ ] Produce anonymized listening files, hashes, performance results, pronunciation notes, and license snapshots in the ignored trial directory.
- [ ] Obtain the user's blind-listening choice and mark one candidate `selected`; no model selection is complete before this step.
- [ ] Commit only scripts, tests, documentation, and non-binary metadata.

### Task 2: Audio Asset and Generation Contracts

**Files:**
- Create: `docs/backend/contracts/audio-asset.md`
- Create: `docs/backend/contracts/tts-generation-job.md`
- Create: `docs/backend/contracts/audio-review-publish.md`
- Create: `schemas/audio-asset-v1.schema.json`
- Create: `tests/schemas/test_audio_asset_schema.py`

**Interfaces:**
- Consumes: selected model, voice, version, preset, license record, source field and source-text fingerprint
- Produces: versioned audio asset, generation job, review status, publication status, and stable public asset identifier contracts

- [ ] Write failing schema tests for title/example assets, source/config fingerprints, immutable provenance, review states, publication replacement, and invalid local paths.
- [ ] Run the focused schema tests and verify expected validation failures.
- [ ] Add the minimum complete v1 contracts and JSON Schema needed to pass them.
- [ ] Run focused and complete Python suites, then commit the contract slice.

### Task 3: Backend Asset Repository and Generation Queue

**Files:**
- Create: `src/omedetou_admin/tts/`
- Modify: `src/omedetou_admin/db.py`
- Modify: `src/omedetou_admin/app.py`
- Create: `tests/admin/test_tts_assets.py`
- Create: `tests/admin/test_tts_jobs.py`

**Interfaces:**
- Consumes: Task 2 contracts and an external synthesis adapter interface
- Produces: asset CRUD, queued generation, two retries, cancellation, archive, and fingerprint invalidation services

- [ ] Write failing repository tests for metadata-only storage, hash naming, exact invalidation rules, published-version preservation, and archive behavior.
- [ ] Implement the minimum database models and repository service.
- [ ] Write failing queue tests for single asset, card, usage and batch requests, progress, failure reasons, retry limit and cancellation.
- [ ] Implement a low-concurrency local queue and process-isolated synthesis adapter; never import an engine into the admin process.
- [ ] Run targeted and complete Python suites, then commit.

### Task 4: Admin Audio Review

**Files:**
- Modify: `src/omedetou_admin/app.py`
- Modify: `src/omedetou_admin/static/index.html`
- Modify: `src/omedetou_admin/static/app.js`
- Create: `tests/admin/test_tts_review_api.py`
- Create: `tests/admin_frontend/tts-review.test.js`

**Interfaces:**
- Consumes: generated assets and queue state from Task 3
- Produces: separate title/example review, rejection reason, playback-text override, preset adjustment, regeneration and publish actions

- [ ] Write failing API and UI tests for all review states, provenance display, invalid transitions, regeneration, and keeping old published audio live.
- [ ] Implement review endpoints and the smallest admin UI needed to pass them.
- [ ] Verify targeted tests, complete Python tests, and complete admin Node tests, then commit.

### Task 5: Learning Audio API

**Files:**
- Modify: `docs/backend/contracts/learning-api.md`
- Modify: `src/omedetou_admin/app.py`
- Create: `tests/admin/test_learning_audio_api.py`

**Interfaces:**
- Consumes: currently published assets only
- Produces: public relative audio URLs and minimal playback metadata for title and each example

- [ ] Write failing tests proving drafts, unreviewed assets, local paths and generation parameters never leak to the learning response.
- [ ] Define the backward-compatible response projection and cache behavior in the contract.
- [ ] Implement the projection and file-serving boundary.
- [ ] Run focused and complete Python suites, then commit.

### Task 6: Source-agnostic Frontend Playback

**Files:**
- Create: `frontend/lib/audio-playback.js`
- Modify: `frontend/app.js`
- Modify: `frontend/styles.css`
- Create: `frontend/tests/audio-playback.test.js`
- Modify: `frontend/README.md`

**Interfaces:**
- Consumes: published audio URLs from Task 5 and an optional disabled-by-default device-TTS adapter
- Produces: `play(sourceId, url)`, `stop()`, state notifications and safe unsupported/error behavior

- [ ] Write failing tests for exact title/example URL selection, mutual exclusion, repeated-click stop, card/usage/route stop, load/end/error restoration, missing assets and optional fallback.
- [ ] Implement the standalone controller and connect existing speaker buttons without embedding playback logic in card rendering.
- [ ] Run the complete frontend suite and existing card, swipe, highlight, multi-usage and real-API tests.
- [ ] Validate on iPhone Safari over the same Wi-Fi and record selected asset, title/example playback, stopping, card switching, silent mode and network failure.
- [ ] Commit the frontend slice.

### Task 7: Documentation and Integration Handoff

**Files:**
- Create: `docs/backend/handoffs/local-tts.md`
- Create: `docs/frontend/handoffs/pre-generated-audio.md`
- Modify: `docs/backend/integration-status.md`
- Modify: `docs/frontend/frontend-status.md` if present on the integration target
- Modify: `docs/project-complete-handoff-2026-09-29.md`

**Interfaces:**
- Consumes: verified results from Tasks 1–6
- Produces: reproducible installation/upgrade, licensing, operation, test, device-validation and integration records

- [ ] Record branch/base/commits, uncommitted changes, selected model and voice, license snapshot, generation operations, tests and iPhone results.
- [ ] Keep the project-wide handoff to a concise cross-module status and link detailed handoffs.
- [ ] Run all Python and frontend suites plus `git diff --check`.
- [ ] Mark the feature `ready_for_integration`, never `integrated`, and commit the handoff.

