# Connection Exercise Backend Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the usage-level connection exercise pipeline from reviewed Grammar Card 1.2 content through Dify-assisted generation, local validation, review, publication, and a read-only learning API.

**Architecture:** Add an independent relational exercise domain beside the existing card tables. Reuse the existing SQLAlchemy session, Sudachi tokenizer, highlight semantics, immutable card-version pattern, FastAPI application, and static admin shell while keeping Dify candidates and authoritative local ranges separate.

**Tech Stack:** Python 3.12, FastAPI, SQLAlchemy 2, Alembic, SQLite, jsonschema, SudachiPy 0.7.0 with `sudachidict_core`, HTTPX, vanilla JavaScript, Node test runner, pytest.

**Spec:** `docs/superpowers/specs/2026-10-07-connection-exercise-backend-design.md`

## Global Constraints

- Do not modify Grammar Card Schema 1.2 or place exercise fields in card payloads.
- Consume only reviewed card content; never reread PDF, XMind, MinerU, or OCR artifacts.
- Reuse SudachiPy 0.7.0 and `sudachidict_core`; do not add another tokenizer.
- Dify returns semantic candidates and never authoritative offsets or direct SQLite writes.
- Persist authoritative ranges as UTF-16 code unit half-open intervals.
- Review and publication are separate recorded actions; generation never auto-publishes.
- A generation failure must not block card review or publication.
- Never commit API keys, administrator credentials, production SQLite data, or generated runtime artifacts.
- Do not implement the formal learner answering UI, learning history, points, wrong-answer notebooks, or spaced repetition.
- Finish the branch as `ready_for_integration`; do not merge it into `main` or mark it `integrated`.

## Review Focus

- Existing `WorkflowStatus.ARCHIVED` represents both the pending-publication repository and true archive; eligibility must use card version actions and version numbers rather than that status alone. Task 3 pins this behavior.
- A usage reorder or card split must preserve a unique binding without silently attaching an exercise to the wrong usage. Task 3 tests unique, missing, and ambiguous matches.
- A Dify timeout after a raw candidate was saved must resume locally without making a second model call. Task 6 tests every safe-stage boundary.
- Emoji, extension-plane kanji, and malformed UTF-16 boundaries must never corrupt answer slices. Task 5 tests all three.
- A published exercise whose source becomes stale must disappear immediately, while an unchanged-source regeneration keeps the old snapshot visible. Tasks 7 and 9 pin both paths.

---

### Task 1: Exercise Schema and Pure Domain Types

**Files:**
- Create: `schemas/connection-exercise-v1.schema.json`
- Create: `src/omedetou_exercises/__init__.py`
- Create: `src/omedetou_exercises/schema.py`
- Create: `src/omedetou_exercises/types.py`
- Create: `tests/exercises/test_schema.py`
- Create: `tests/exercises/fixtures/valid-connection-exercise-v1.json`
- Create: `tests/exercises/fixtures/invalid-connection-exercise-v1.json`

**Interfaces:**
- Produces: `validate_exercise(document: dict) -> None`, `ExerciseValidationError`, `CandidateStatus`, `ExerciseStatus`, and immutable issue/value dataclasses used by later tasks.

- [ ] **Step 1: Write failing schema tests** for a valid four-option document and rejection of duplicate option IDs, absent `correct_option_id`, illegal UTF-16 ranges, missing source fingerprints, and backend-only fields.
- [ ] **Step 2: Run** `python -m pytest tests/exercises/test_schema.py -q`; expect import or schema failures.
- [ ] **Step 3: Implement the JSON Schema and `validate_exercise(document: dict) -> None`**, fixing `schema_version` to `1.0` and `exercise_type` to `connection_choice`.
- [ ] **Step 4: Run** the schema tests; expect all pass.
- [ ] **Step 5: Commit** with `feat: define connection exercise schema`.

### Task 2: SQLite Models and Migration

**Files:**
- Modify: `src/omedetou_admin/models.py`
- Create: `alembic/versions/0005_connection_exercises.py`
- Create: `tests/admin/test_connection_migration.py`
- Create: `tests/admin/test_connection_models.py`

**Interfaces:**
- Consumes: Task 1 enums and document contract.
- Produces: ORM models `ConnectionCandidate`, `ConnectionGenerationJob`, `ConnectionRawCandidate`, `ConnectionExercise`, `ConnectionExerciseVersion`, `ConnectionPublication`, and `ConnectionReviewIssue` with repository-visible relationships.

- [ ] **Step 1: Write failing migration/model tests** asserting all seven tables, foreign keys, unique source usage key, per-exercise version uniqueness, publication history, active idempotency protection, and downgrade isolation from `cards`.
- [ ] **Step 2: Run** `python -m pytest tests/admin/test_connection_migration.py tests/admin/test_connection_models.py -q`; expect missing tables/models.
- [ ] **Step 3: Add focused ORM models and migration `0005`** without changing existing card columns or enums.
- [ ] **Step 4: Run** the two test files and an upgrade/downgrade/upgrade cycle; expect pass.
- [ ] **Step 5: Commit** with `feat: persist connection exercise lifecycle`.

### Task 3: Eligibility, Usage Identity, and Staleness

**Files:**
- Create: `src/omedetou_exercises/fingerprints.py`
- Create: `src/omedetou_exercises/eligibility.py`
- Create: `src/omedetou_admin/connection_repository.py`
- Modify: `src/omedetou_admin/card_service.py`
- Create: `tests/exercises/test_eligibility.py`
- Create: `tests/admin/test_connection_candidates.py`

**Interfaces:**
- Produces: `fingerprint_source(card: dict, usage_index: int) -> SourceFingerprintSet`, `eligible_usage(card: Card, usage_index: int) -> EligibilityResult`, `reconcile_card_usages(card: Card) -> ReconciliationResult`, and candidate repository CRUD.
- Consumes: existing `validate_document`, `validate_highlights`, `CardVersion.action`, and Task 2 models.

- [ ] **Step 1: Write failing tests** for empty connection/example/highlights, multi-usage independence, reviewed-current-version detection, old reviewed versions followed by a new draft, dynamically discovered historical cards, and the three review choices.
- [ ] **Step 2: Add failing identity tests** for reorder preservation, unique split migration, missing usage, duplicate fingerprint ambiguity, and normalization stability.
- [ ] **Step 3: Add failing staleness tests** proving grammar/connection/example/highlights changes stale the exercise while meaning/Chinese/reading/notes/collocations/source-display changes do not.
- [ ] **Step 4: Run** the two test files; expect missing APIs.
- [ ] **Step 5: Implement deterministic NFC fingerprints, eligibility, identity reconciliation, and the review-choice transaction hook.** Use latest version action plus version number; do not infer review completion from `WorkflowStatus.ARCHIVED` alone.
- [ ] **Step 6: Run** the tests; expect pass.
- [ ] **Step 7: Commit** with `feat: track eligible connection exercise usages`.

### Task 4: Sudachi Morphology Evidence

**Files:**
- Create: `src/omedetou_exercises/morphology.py`
- Create: `tests/exercises/test_morphology.py`

**Interfaces:**
- Produces: `analyze_sentence(sentence: str) -> list[MorphemeEvidence]` and `compare_analysis(candidate: CandidateAnalysis, evidence: Sequence[MorphemeEvidence], answer_range: CodepointRange) -> tuple[ExerciseIssue, ...]`.
- Consumes: the cached tokenizer approach in `omedetou_cards.reading`.

- [ ] **Step 1: Write failing tests** asserting surface, dictionary form, normalized form, POS tuple, inflection type/form, reading, OOV, and deterministic codepoint spans for known and OOV tokens.
- [ ] **Step 2: Write failing contradiction tests** for mismatched lemma, POS, inflection, and a non-contradictory partial model response.
- [ ] **Step 3: Run** `python -m pytest tests/exercises/test_morphology.py -q`; expect missing module.
- [ ] **Step 4: Implement cached Sudachi analysis and conservative contradiction reporting** without making teaching-grammar decisions.
- [ ] **Step 5: Run** the test file; expect pass.
- [ ] **Step 6: Commit** with `feat: add connection morphology evidence`.

### Task 5: Dify Candidate Contract and Local Finalization

**Files:**
- Create: `schemas/connection-exercise-candidate-v1.schema.json`
- Create: `src/omedetou_exercises/candidate.py`
- Create: `src/omedetou_exercises/validation.py`
- Create: `tests/exercises/test_candidate.py`
- Create: `tests/exercises/test_validation.py`

**Interfaces:**
- Produces: `parse_candidate(raw: str) -> dict`, `finalize_candidate(source: ExerciseSource, candidate: dict, morphology: Sequence[MorphemeEvidence]) -> FinalizationResult`, `utf16_offset`, and `utf16_slice`.
- Consumes: Task 1 exercise validation, Task 3 source fingerprints, Task 4 evidence, and Grammar Card 1.2 highlights.

- [ ] **Step 1: Write failing candidate tests** for valid JSON, code fences/reasoning wrappers, unknown fields, model-supplied offsets, invalid status, wrong option count, and missing issues on `needs_review`.
- [ ] **Step 2: Write failing location tests** for unique answer before target group, repeated surface ambiguity, multiple groups, discontinuous highlights, overlap, cross-line answers, answer after grammar, and absent surface.
- [ ] **Step 3: Write failing UTF-16 tests** for BMP Japanese, emoji before the answer, extension-plane kanji, surrogate-splitting ranges, and exact sentence reconstruction.
- [ ] **Step 4: Write failing option tests** for NFC/whitespace duplicates, absent answer, multiple equivalent correct options, empty text, and stable correct-option linkage independent of order.
- [ ] **Step 5: Run** both test files; expect failures.
- [ ] **Step 6: Implement strict candidate parsing and deterministic finalization.** Model offsets are rejected; only locally derived UTF-16 ranges enter the exercise document.
- [ ] **Step 7: Run** both test files; expect pass.
- [ ] **Step 8: Commit** with `feat: validate connection exercise candidates`.

### Task 6: Independent Dify Workflow and Recoverable Generation Jobs

**Files:**
- Create: `dify/connection-exercise-generation-v1.yml`
- Create: `prompts/connection-exercise-generation-v1.md`
- Create: `examples/connection-exercises/input-v1.json`
- Create: `examples/connection-exercises/candidate-v1.json`
- Create: `src/omedetou_admin/connection_dify_client.py`
- Create: `src/omedetou_admin/connection_jobs.py`
- Modify: `src/omedetou_admin/secret_store.py`
- Modify: `src/omedetou_admin/config.py`
- Modify: `src/omedetou_admin/app.py`
- Create: `tests/workflow/test_connection_dify_dsl.py`
- Create: `tests/admin/test_connection_dify_client.py`
- Create: `tests/admin/test_connection_jobs.py`

**Interfaces:**
- Produces: `ConnectionDifyClient.run(payload: dict, user_id: str) -> str`, `ConnectionJobService.enqueue(candidate_ids: list[int], regenerate: bool = False) -> BatchResult`, and `run_next() -> JobRunResult | None`.
- Consumes: Tasks 2–5 repositories, morphology, parser, and finalizer.

- [ ] **Step 1: Write failing DSL/prompt tests** proving the workflow is independent, accepts explicit JSON fields, requests one answer plus three distractors, emits no offsets, and returns `needs_review` with issues when uncertain.
- [ ] **Step 2: Write failing client tests** for a separate `app-` credential, successful output, 401, timeout, network failure, empty output, and secret redaction.
- [ ] **Step 3: Write failing job tests** for batch partial success, active idempotency, retry counts, safe stages, saved-raw-candidate resume without a second Dify call, and restart recovery.
- [ ] **Step 4: Run** the three test files; expect failures.
- [ ] **Step 5: Implement the DSL, prompt, separate secret slot/client, and persistent single-worker job service.** Save each safe stage before advancing job state.
- [ ] **Step 6: Run** the three test files; expect pass.
- [ ] **Step 7: Commit** with `feat: generate connection exercises with dify`.

### Task 7: Exercise Review, Versioning, Publication, and Archive Service

**Files:**
- Create: `src/omedetou_admin/connection_service.py`
- Create: `tests/admin/test_connection_service.py`
- Modify: `src/omedetou_admin/deletion_service.py`

**Interfaces:**
- Produces: `save_draft`, `approve`, `publish`, `approve_and_publish`, `regenerate`, `skip`, `restore`, `archive`, and guarded deletion methods with optimistic version arguments.
- Consumes: Task 2 models, Task 5 validation, Task 6 job enqueueing, and existing backup directory conventions.

- [ ] **Step 1: Write failing state-transition tests** covering generation failure, needs-review edits, approval, separate publication, shortcut ordering, stale rejection, skip/restore, archive/restore, and illegal transitions.
- [ ] **Step 2: Write failing version tests** proving generation and every manual edit create immutable versions, publication creates immutable snapshots, unchanged-source regeneration keeps the old snapshot, and new publication supersedes without deleting history.
- [ ] **Step 3: Write failing concurrency/deletion tests** for stale expected versions, atomic rollback, published hard-delete rejection, and backup-before-unpublished-delete.
- [ ] **Step 4: Run** `python -m pytest tests/admin/test_connection_service.py -q`; expect missing service.
- [ ] **Step 5: Implement the service and backup integration.** Keep approve and publish as two database events even in the shortcut.
- [ ] **Step 6: Run** the service tests; expect pass.
- [ ] **Step 7: Commit** with `feat: review and publish connection exercises`.

### Task 8: Management APIs and Admin Interface

**Files:**
- Create: `src/omedetou_admin/api/connection_exercises.py`
- Modify: `src/omedetou_admin/schemas.py`
- Modify: `src/omedetou_admin/app.py`
- Modify: `src/omedetou_admin/static/index.html`
- Modify: `src/omedetou_admin/static/app.js`
- Modify: `src/omedetou_admin/static/components.js`
- Modify: `src/omedetou_admin/static/styles.css`
- Create: `tests/admin/test_connection_api.py`
- Create: `frontend/tests/connection-admin-ui.test.js`

**Interfaces:**
- Produces: candidate discovery/filtering, batch add/generate/skip/retry/regenerate endpoints; exercise detail/edit/approve/publish/archive endpoints; and matching admin routes/views.
- Consumes: Tasks 3, 6, and 7 services.

- [ ] **Step 1: Write failing API tests** for source/batch/card/status filters, usage-level selection, batch per-item results, idempotent generation, retry, regenerate, edit, approval, publication, archive, restore, and validation errors.
- [ ] **Step 2: Write failing UI tests** for navigation, candidate checkboxes/select-all, source and batch filters, task failures, review evidence, option editing, target group selection, preview reconstruction, and separate approval/publication controls.
- [ ] **Step 3: Run** both test files; expect missing routes/UI.
- [ ] **Step 4: Implement thin FastAPI routes and focused UI renderers** backed only by domain services; do not duplicate eligibility or validation in JavaScript.
- [ ] **Step 5: Run** both test files plus existing admin tests; expect pass.
- [ ] **Step 6: Commit** with `feat: add connection exercise admin workspace`.

### Task 9: Read-Only Learning API and Exact Stale Filtering

**Files:**
- Create: `src/omedetou_admin/api/connection_learning.py`
- Modify: `src/omedetou_admin/app.py`
- Create: `tests/admin/test_connection_learning_api.py`
- Create: `docs/backend/contracts/connection-exercise-learning-api.md`

**Interfaces:**
- Produces: `GET /api/learning/connection-exercises` returning current Connection Exercise Schema 1.0 publications.
- Consumes: Task 1 validation, Task 3 current fingerprints, and Task 7 publication records.

- [ ] **Step 1: Write failing tests** for published-valid inclusion; draft, approved-only, archived, stale, invalid-schema, missing-source, archived-source-card, and fingerprint-mismatch exclusion; empty HTTP 200; correct-option ID with non-fixed option order.
- [ ] **Step 2: Add the Review Focus regression** proving unchanged-source regeneration retains the old publication until the new version is published, while a related source change removes it immediately.
- [ ] **Step 3: Run** `python -m pytest tests/admin/test_connection_learning_api.py -q`; expect 404 or import failure.
- [ ] **Step 4: Implement the read-only route and contract** without exposing raw candidates, morphology details, drafts, issues, or backend status.
- [ ] **Step 5: Run** the API tests; expect pass.
- [ ] **Step 6: Commit** with `feat: publish connection exercises to learning api`.

### Task 10: Documentation, Real Samples, and Complete Verification

**Files:**
- Create: `docs/backend/contracts/connection-exercise-data.md`
- Create: `docs/backend/contracts/connection-exercise-review-publish.md`
- Create: `docs/backend/handoffs/connection-exercises.md`
- Create: `docs/connection-exercise-dify-guide.md`
- Create: `docs/connection-exercise-migration-guide.md`
- Create: `docs/connection-exercise-admin-guide.md`
- Create: `docs/connection-exercise-sample-validation.md`
- Modify: `docs/backend/README.md`
- Modify: `docs/backend/integration-status.md`
- Modify: `docs/backend/branch-prompts.md`
- Modify: `docs/project-complete-handoff-2026-09-29.md`
- Modify: `tests/docs/test_backend_coordination_docs.py`

**Interfaces:**
- Consumes: every implemented contract and verified command from Tasks 1–9.
- Produces: operator, integration, migration, Dify deployment, downstream frontend, and real-language validation handoff.

- [ ] **Step 1: Write failing documentation contract tests** for all required files, stable API path, schema/workflow versions, `ready_for_integration`, migration rollback, and downstream frontend contract links.
- [ ] **Step 2: Run** `python -m pytest tests/docs/test_backend_coordination_docs.py -q`; expect failures.
- [ ] **Step 3: Write the focused documentation** and only a cross-module summary/link in the project-wide handoff.
- [ ] **Step 4: Run five real reviewed usages** covering verb, noun, い-adjective, な-adjective, and compound clause/fixed expression; record Dify version, generated exercise, local validation, manual language verdict, and unresolved risks without exposing secrets.
- [ ] **Step 5: Run complete verification:**
  - `python -m pytest tests -q -p no:cacheprovider`
  - `node --test frontend/tests/*.test.js`
  - repository PowerShell contract tests relevant to cards/workflow/admin
  - Alembic upgrade/downgrade/upgrade on a temporary SQLite database
  - `git diff --check`
- [ ] **Step 6: Perform browser smoke testing** for candidate selection, generation, failure retry, review edit, approve, publish, stale withdrawal, archive, and learning API visibility using an isolated temporary database.
- [ ] **Step 7: Update the handoff with exact results, remaining manual Dify deployment actions, known risks, branch/base/commits, integration commands, and frontend contract paths; set only `ready_for_integration`.
- [ ] **Step 8: Commit** with `docs: hand off connection exercise backend`.
