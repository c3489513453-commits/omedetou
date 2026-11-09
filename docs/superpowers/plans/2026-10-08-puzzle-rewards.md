# Puzzle Rewards Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Deliver a complete local single-user monthly puzzle reward loop: admin image publishing, persistent cross-day practice progress, idempotent rewards, and the learning-side puzzle calendar.

**Architecture:** FastAPI and SQLAlchemy own the authoritative default user, frozen practice sessions, Beijing-day summaries, immutable monthly puzzle publications, and reward transactions. Pillow generates a square master image plus 25 deterministic image regions, while the browser renders saved complementary jigsaw edges with SVG/CSS masks and uses the existing App shell and `#/rewards` route.

**Tech Stack:** Python 3.12, FastAPI, SQLAlchemy 2, Alembic, SQLite, Pillow, vanilla ES modules, Node test runner.

**Spec:** `docs/superpowers/specs/2026-10-08-puzzle-rewards-design.md`

## Global Constraints

- Use timezone `Asia/Shanghai` for day and month qualification.
- A learning day requires 30 unique completed questions across both practice types and all N levels, unless a reward is granted that day.
- A monthly puzzle is exactly `5 × 5`; one reward per user per day; no duplicate piece; no reward after 25 pieces.
- Do not change Grammar Card Schema 1.2 or Connection Exercise Schema 1.0.
- Learning pages consume only learning APIs; they never read SQLite, admin drafts, or disk paths.
- Reuse the existing Hash router, shared level, App shell, design tokens, and bottom navigation.
- Work on `feat/puzzle-rewards`; do not merge into `main`, publish, or modify the user's original Desktop image.

## Review Focus

- A completion request retried after the reward transaction must return the same piece, covered in Task 4.
- A session spanning a Beijing midnight must attribute questions to their actual completion dates and the reward to the session completion date, covered in Tasks 3 and 4.
- A published puzzle with one missing or corrupt generated asset must not be exposed to learning clients, covered in Tasks 2 and 5.
- Concurrent same-day completion requests must not create two rewards, covered in Task 4.
- A source question removed after session creation must not reset completed work or make the session impossible to finish, covered in Task 3.

---

### Task 1: Puzzle and Practice Persistence Foundation

**Files:**
- Create: `alembic/versions/0007_puzzle_rewards.py`
- Modify: `src/omedetou_admin/models.py`
- Test: `tests/admin/test_puzzle_models.py`
- Test: `tests/admin/test_puzzle_migration.py`

**Interfaces:**
- Produces SQLAlchemy models `LearningUser`, `PracticeSession`, `PracticeSessionItem`, `LearningDaySummary`, `Puzzle`, `PuzzleVersion`, `PuzzlePiece`, `UserPuzzleProgress`, and `PuzzleReward`.
- Produces enum/string statuses fixed by the spec and database uniqueness constraints for daily rewards and monthly pieces.

- [ ] Write model and migration tests that assert the nine tables, foreign keys, unique constraints, defaults, and migration `0006 → 0007 → 0006`.
- [ ] Run the tests and verify they fail because revision `0007` and the models do not exist.
- [ ] Add the minimal SQLAlchemy models and Alembic migration.
- [ ] Run the task tests and the existing admin model/migration tests; expect all to pass.
- [ ] Commit as `feat: add puzzle reward persistence`.

### Task 2: Safe Image Storage and 5×5 Puzzle Generation

**Files:**
- Modify: `pyproject.toml`
- Modify: `uv.lock`
- Modify: `src/omedetou_admin/config.py`
- Create: `src/omedetou_admin/puzzle_storage.py`
- Create: `src/omedetou_admin/puzzle_service.py`
- Test: `tests/admin/test_puzzle_storage.py`
- Test fixture: `tests/admin/fixtures/puzzle-source.png`

**Interfaces:**
- Produces `PuzzleStorage.store_upload(stream, filename)`, `generate_version(source, crop, version_id)`, `public_path(relative_path)`, and `remove_draft(version_id)`.
- Produces a manifest containing master image metadata, 25 piece records, and complementary `flat/tab/blank` edges.

- [ ] Add failing tests for PNG/JPEG/WebP acceptance, invalid formats, decoded pixel limit, EXIF orientation, square crop validation, 25 regions, edge pairing, atomic failure cleanup, and corrupt/missing output rejection.
- [ ] Run tests; expect failures because storage and Pillow support do not exist.
- [ ] Add Pillow to project dependencies, add `puzzle_root`, upload and pixel limits to settings, and implement atomic image storage/generation.
- [ ] Generate only a synthetic distributable test fixture; do not copy the Desktop image into Git.
- [ ] Run task tests and existing source/audio storage tests; expect all to pass.
- [ ] Commit as `feat: generate monthly puzzle assets`.

### Task 3: Persistent Practice Sessions and Learning Days

**Files:**
- Create: `src/omedetou_admin/practice_service.py`
- Create: `src/omedetou_admin/api/practice.py`
- Modify: `src/omedetou_admin/app.py`
- Modify: `src/omedetou_admin/schemas.py`
- Test: `tests/admin/test_practice_progress.py`
- Test: `tests/admin/test_practice_api.py`

**Interfaces:**
- Produces `get_or_create_session(user_id, practice_type, level, question_ids)` with frozen ordered IDs.
- Produces idempotent `complete_question(session_id, question_id, completed_at)` and `complete_session(session_id, completed_at)`.
- Produces learning endpoints for session resume, question completion, and round completion; Task 4 augments the completion result with reward status.

- [ ] Add failing tests for separate type/level sessions, cross-day resume, duplicate question completion, 30-question aggregation across sessions, Shanghai midnight, removed pending questions, and next-round creation.
- [ ] Run tests; expect missing service/router failures.
- [ ] Implement the service and API using server-side Shanghai dates and the default user.
- [ ] Run task tests plus existing learning APIs; expect all to pass.
- [ ] Commit as `feat: persist practice progress and learning days`.

### Task 4: Transactional Monthly Reward Issuance

**Files:**
- Create: `src/omedetou_admin/puzzle_rewards.py`
- Modify: `src/omedetou_admin/practice_service.py`
- Modify: `src/omedetou_admin/api/practice.py`
- Test: `tests/admin/test_puzzle_rewards.py`

**Interfaces:**
- Produces `issue_reward_for_completed_session(session_id, completed_at, chooser)` returning `awarded`, `already_claimed_today`, `month_completed`, or `month_unavailable`.
- Consumes only published, effective, complete puzzle versions from Task 2 and persists the chosen piece in one transaction.

- [ ] Add failing tests for random remaining selection, duplicate/retried completion, daily shared cap, no active month, no retroactive award, 25-piece cap, reward-implies-learning-day, concurrent uniqueness, and deterministic recovery after response loss.
- [ ] Run tests; expect missing reward service failures.
- [ ] Implement the minimal transaction and make session completion return the stable result.
- [ ] Run task tests and practice tests; expect all to pass.
- [ ] Commit as `feat: award idempotent monthly puzzle pieces`.

### Task 5: Admin Puzzle APIs and “拼图” Workspace

**Files:**
- Create: `src/omedetou_admin/api/puzzles.py`
- Modify: `src/omedetou_admin/app.py`
- Create: `src/omedetou_admin/static/puzzle-ui.js`
- Modify: `src/omedetou_admin/static/app.js`
- Modify: `src/omedetou_admin/static/index.html`
- Modify: `src/omedetou_admin/static/styles.css`
- Test: `tests/admin/test_puzzle_api.py`
- Test: `frontend/tests/admin-puzzle-ui.test.js`

**Interfaces:**
- Produces admin list/create/upload/crop-generate/preview/publish/deactivate endpoints and read-only reward records.
- Produces one top-level sidebar item `拼图` and hash route `#/puzzles` with management and reward-record views.

- [ ] Add failing API tests for drafts, month conflict, generation prerequisites, immutable published versions, future publication, asset integrity, and reward-record reads.
- [ ] Add failing Node tests for the sidebar, upload/crop/generate flow, both previews, published lock state, and readable failures.
- [ ] Run both test files; expect route/module failures.
- [ ] Implement APIs and the minimal admin workspace without manual reward mutation controls.
- [ ] Run task tests plus existing admin UI/API tests; expect all to pass.
- [ ] Commit as `feat: add admin puzzle workspace`.

### Task 6: Learning Puzzle APIs

**Files:**
- Modify: `src/omedetou_admin/api/learning.py`
- Test: `tests/admin/test_puzzle_learning_api.py`

**Interfaces:**
- Produces `GET /api/learning/puzzles/current`, `/api/learning/puzzles/{year_month}`, and `/api/learning/puzzles/months`.
- Responses expose public assets, piece coordinates/edges/acquired state, calendar marks, totals and streaks; they never expose drafts or disk paths.

- [ ] Add failing tests for current/history responses, future rejection, unavailable month, incomplete asset exclusion, thin/solid calendar marks, totals/streaks, and no admin-field leakage.
- [ ] Run tests; expect 404 failures.
- [ ] Implement read-only projections and public puzzle asset serving.
- [ ] Run task tests and all existing learning API tests; expect all to pass.
- [ ] Commit as `feat: expose learning puzzle progress`.

### Task 7: Learning-Side Puzzle Calendar Page

**Files:**
- Create: `frontend/data/puzzle-rewards.js`
- Create: `frontend/components/puzzle-rewards.js`
- Create: `frontend/lib/puzzle-mask.js`
- Modify: `frontend/app.js`
- Modify: `frontend/styles/app.css`
- Test: `frontend/tests/puzzle-rewards.test.js`
- Modify: `frontend/tests/app-controller.test.js`

**Interfaces:**
- Consumes Task 6 response without fallback fixtures.
- Produces current-month jigsaw masks, history grid mode, month navigation, progress, calendar circles, loading/empty/error states, and retry behavior inside the existing App shell.

- [ ] Add failing tests for response validation, SVG edge path pairing, current/history rendering, thin versus solid dates, inaccessible future navigation, unavailable month, and retry.
- [ ] Run tests; expect missing modules and rewards route still showing the placeholder.
- [ ] Implement focused data/model/view modules and replace only the existing rewards placeholder branch in `frontend/app.js`.
- [ ] Run task tests and the entire frontend Node suite; expect all to pass.
- [ ] Commit as `feat: add monthly puzzle reward page`.

### Task 8: Connect Meaning and Connection Practice to Persistent Progress

**Files:**
- Create: `frontend/data/practice-progress.js`
- Modify: `frontend/meaning-practice-app.js`
- Modify: `frontend/app.js`
- Modify: `frontend/components/meaning-practice.js`
- Modify: `frontend/components/connection-practice.js`
- Test: `frontend/tests/practice-progress.test.js`
- Modify: `frontend/tests/meaning-practice-app.test.js`
- Modify: `frontend/tests/connection-learning.test.js`
- Modify: `frontend/tests/app-controller.test.js`

**Interfaces:**
- Consumes Task 3 session APIs and Task 4 completion result.
- Meaning and connection flows resume their own level/type session, record each uniquely completed question, finish the session after the frozen deck is complete, and render the four reward outcomes with “查看拼图”.

- [ ] Add failing tests for resuming frozen sessions, recording only final question completion, surviving reload, separate type/level progress, finish/reward statuses, and navigation to rewards.
- [ ] Run tests; expect missing progress client and existing memory-only behavior.
- [ ] Implement the shared API client and adapt both controllers without duplicating shared level or navigation.
- [ ] Run task tests, the full frontend suite, and practice backend tests; expect all to pass.
- [ ] Commit as `feat: connect practice completion to puzzle rewards`.

### Task 9: Documentation, Sample Image Acceptance, and Full Regression

**Files:**
- Create: `docs/frontend/features/puzzle-rewards.md`
- Modify: `docs/frontend/frontend-status.md`
- Modify: `docs/frontend/frontend-architecture.md`
- Modify: `docs/frontend/frontend-data-contract.md`
- Modify: `docs/project-complete-handoff-2026-09-29.md`
- Modify: `README.md`

**Interfaces:**
- Documents real routes, storage, statuses, tests, limitations, branch HEAD and merge state.

- [ ] Run the full Python suite, full Node suite, migration upgrade/downgrade test, and `git diff --check`; record exact results.
- [ ] Start isolated backend/frontend previews using temporary data, upload a copy of the user-provided windmill image through the admin UI, generate and publish a test month, complete a controlled practice session, and verify current/history displays at 375, 390 and 430 CSS px.
- [ ] Keep the original Desktop image unchanged and exclude temporary generated assets/database from Git.
- [ ] Update focused frontend docs and append a concise implementation-stage handoff that separates implemented, tested, committed, merged and published.
- [ ] Commit as `docs: hand off puzzle rewards implementation`.
