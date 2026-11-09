# Example Grammar Highlights Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add trustworthy, editable UTF-16 grammar highlight ranges from Dify candidate output through Schema 1.2, review, publication, and the learning API.

**Architecture:** Dify emits ordered surface groups without offsets. A shared Python highlight module uniquely locates those surfaces, converts code-point positions to UTF-16 ranges, and validates every formal range; ambiguous or invalid data becomes an explicit blocking review issue. Existing JSON database columns carry Schema 1.2 through drafts, versions, publication snapshots, and the learning response.

**Tech Stack:** Python 3.12, JSON Schema 2020-12, FastAPI, SQLAlchemy JSON fields, vanilla JavaScript admin UI, Dify workflow YAML, pytest, Node test runner.

**Spec:** `docs/superpowers/specs/2026-10-04-example-grammar-highlights-design.md`

## Global Constraints

- Formal offsets are UTF-16 code-unit half-open ranges `[start, end)`.
- Dify never emits offsets; it emits ordered `grammar_matches[].surfaces` only.
- No title-based, leftmost, nearest, normalized, or partial-match guessing is allowed.
- Any missing, ambiguous, overlapping, out-of-order, or mismatched result blocks review and publication.
- Schema 1.0 and 1.1 remain importable; only validated Schema 1.2 payloads enter the current learning response.
- Do not modify mobile visual styles or merge this branch into `main`.

## Review Focus

- A supplementary-plane character or emoji before the grammar changes UTF-16 offsets without changing Python code-point indexes; highlight slicing must still round-trip.
- Repeated surface text with fewer reported matches than possible placements must be ambiguous, never leftmost-selected.
- A split match must not join surfaces across two newline-separated example sentences.
- Editing `example.ja` without updating highlights must save a draft but create a blocking issue.
- Legacy published 1.1 payloads must remain stored but must not be relabeled or returned as valid 1.2 cards.

---

### Task 1: UTF-16 highlight domain module

**Files:**
- Create: `src/omedetou_cards/highlights.py`
- Create: `tests/cards/test_highlights.py`

**Interfaces:**
- Produces: `resolve_grammar_matches(japanese: str | None, matches: object) -> HighlightResolution`
- Produces: `validate_highlights(japanese: str | None, highlights: object, *, require_match: bool) -> tuple[HighlightIssue, ...]`
- Produces: UTF-16 conversion and safe-slicing helpers used only through this module.

- [ ] Write failing tests for continuous, split, repeated, inflected, newline-separated, ambiguous, missing-surface, wrong-order, overlap, supplementary CJK, emoji, and broken-surrogate inputs.
- [ ] Run `python -m pytest tests/cards/test_highlights.py -q` and verify failures are caused by the missing module.
- [ ] Implement exact occurrence enumeration, global unique-solution selection, line-boundary enforcement, UTF-16 conversion, and semantic validation.
- [ ] Run the focused tests and verify all pass.
- [ ] Commit with `feat: resolve grammar highlight ranges`.

### Task 2: Schema 1.2 and legacy schema routing

**Files:**
- Create: `schemas/grammar-card-v1.2.schema.json`
- Modify: `src/omedetou_cards/schema.py`
- Create: `tests/cards/fixtures/valid-highlights-v1.2.json`
- Modify: `tests/cards/test_schema.py`

**Interfaces:**
- Consumes: formal highlight shape and semantic rules from Task 1.
- Produces: `load_schema("1.2")` and structural validation for required `example.highlights`.

- [ ] Add failing tests for valid grouped ranges, missing highlights, null-ja/nonempty-highlights, invalid kind/group/range types, while retaining 1.0/1.1 validation.
- [ ] Run the Schema tests and confirm the new cases fail.
- [ ] Add the complete 1.2 Schema and register it without modifying old Schema files.
- [ ] Run `python -m pytest tests/cards/test_schema.py -q` and verify it passes.
- [ ] Commit with `feat: add grammar card schema 1.2`.

### Task 3: Dify candidate contract and prompts

**Files:**
- Modify: `src/omedetou_cards/candidate.py`
- Modify: `prompts/grammar-card-candidate-v1.md`
- Modify: `prompts/grammar-card-repair-v1.md`
- Modify: `dify/grammar-card-extraction-v1.yml`
- Modify: `tests/cards/test_candidate.py`
- Modify: `tests/workflow/test_dify_dsl.py`
- Modify: `tests/workflow/test_workflow_prompts.py`

**Interfaces:**
- Produces: candidate examples containing required `grammar_matches: [{surfaces: [str, ...]}, ...]` and no offsets.
- Consumes: current Dify candidate parsing and one-repair boundary.

- [ ] Write failing candidate and prompt tests proving all three Dify branches request exact ordered surfaces, repeated matches, empty arrays for null examples, review issues for uncertainty, and prohibit offsets.
- [ ] Run the focused candidate/workflow tests and confirm failures.
- [ ] Extend the candidate-only JSON Schema separately from formal Schema 1.2; update prompts and embedded YAML prompt text consistently.
- [ ] Run the focused tests and confirm they pass.
- [ ] Commit with `feat: collect grammar surfaces from dify`.

### Task 4: Finalization and processing pipeline

**Files:**
- Modify: `src/omedetou_cards/finalize.py`
- Modify: `src/omedetou_admin/processing_pipeline.py`
- Modify: `src/omedetou_admin/processing_service.py`
- Modify: `tests/cards/test_candidate_finalize.py`
- Modify: `tests/admin/test_processing_pipeline.py`
- Modify: `tests/admin/test_processing_api.py`
- Modify: `tests/admin/test_source_processing_e2e.py`
- Modify: `tests/workflow/test_finalize_api.py`

**Interfaces:**
- Consumes: Task 1 resolver and Task 3 candidate matches.
- Produces: Schema 1.2 cards containing formal highlights only; pipeline version `1.2-highlights-v1`.

- [ ] Write failing tests for successful conversion and every resolver failure becoming an empty array plus explicit review issue without dropping the card.
- [ ] Add failing tests proving normal and review-candidate processing paths both enrich highlights and cannot reuse the 1.1 task version.
- [ ] Run the focused tests and confirm failures.
- [ ] Integrate the resolver after model extraction and before formal validation; remove `grammar_matches`; upgrade final document and pipeline versions.
- [ ] Run the focused tests and verify they pass.
- [ ] Commit with `feat: finalize candidate grammar highlights`.

### Task 5: Legacy import, draft issues, versions, and publication

**Files:**
- Modify: `src/omedetou_admin/card_service.py`
- Modify: `tests/admin/test_import_versions.py`
- Modify: `tests/admin/test_cards_api.py`
- Modify: `tests/admin/test_source_management.py`
- Modify: `tests/admin/test_config_db.py` if issue assertions require it.

**Interfaces:**
- Consumes: Task 1 semantic validator and Task 2 Schema 1.2.
- Produces: legacy normalization to editable drafts, precise `grammar_highlight_*` review issues, and Schema 1.2 publication.

- [ ] Write failing tests for 1.0/1.1 import, null example compatibility, legacy Japanese examples receiving empty highlights plus blocking issues, draft issue recalculation, text edits invalidating ranges, version restore, and successful re-publication.
- [ ] Write failing tests proving original/draft/version/published payloads preserve highlights and unresolved/mismatched ranges block review completion and publication.
- [ ] Run the focused admin tests and confirm failures.
- [ ] Implement legacy draft normalization and server-side issue reconciliation without changing database columns or rewriting history.
- [ ] Upgrade publication wrappers to 1.2 and require both structural and semantic validation.
- [ ] Run the focused tests and verify they pass.
- [ ] Commit with `feat: enforce highlight publication review`.

### Task 6: Admin display and structured editing

**Files:**
- Modify: `src/omedetou_admin/static/components.js`
- Modify: `src/omedetou_admin/static/app.js`
- Modify: `src/omedetou_admin/static/styles.css`
- Modify: `frontend/tests/admin-ui.test.js`

**Interfaces:**
- Consumes: `example.highlights` from card detail responses.
- Produces: escaped preview plus editable group/start/end/surface rows in saved draft payloads.

- [ ] Write failing Node tests for safe preview rendering, editor fields, add/remove controls, multi-group preservation, invalid preview fallback, and draft serialization.
- [ ] Run `node --test frontend/tests/*.test.js` and confirm the new cases fail.
- [ ] Implement focused UI components and event handling without changing the learning/mobile visual style.
- [ ] Run all frontend tests and verify they pass.
- [ ] Commit with `feat: edit example grammar highlights`.

### Task 7: Learning API 1.2 boundary

**Files:**
- Modify: `src/omedetou_admin/api/learning.py`
- Modify: `tests/admin/test_cards_api.py`

**Interfaces:**
- Consumes: published Schema 1.2 payloads and Task 1 semantic validation.
- Produces: `/api/learning/cards` response with top-level `schema_version: "1.2"` and no candidate fields.

- [ ] Write failing API tests for valid 1.2 cards, exclusion of 1.0/1.1 and semantically invalid payloads, grouped/repeated ranges, and absence of `grammar_matches`.
- [ ] Run the focused API tests and confirm failures.
- [ ] Upgrade response assembly and validate each published payload structurally and semantically before inclusion.
- [ ] Run the focused tests and verify they pass.
- [ ] Commit with `feat: publish schema 1.2 learning cards`.

### Task 8: Contracts and handoffs

**Files:**
- Modify: `docs/backend/contracts/card-data.md`
- Modify: `docs/backend/contracts/review-publish.md`
- Create: `docs/backend/contracts/learning-api.md`
- Modify: `docs/backend/handoffs/dify-integration.md`
- Create: `docs/backend/handoffs/example-grammar-highlights.md`
- Modify: `docs/backend/handoffs/card-review.md`
- Modify: `docs/backend/handoffs/learning-api.md`
- Modify: `docs/backend/integration-status.md`
- Modify: `docs/project-complete-handoff-2026-09-29.md`
- Modify: `tests/docs/test_backend_coordination_docs.py`

**Interfaces:**
- Produces: stable cross-branch contract for Schema 1.2, UTF-16 offsets, Dify deployment, review, and mobile consumption.

- [ ] Write failing documentation tests requiring the learning contract and highlight handoff to be indexed and versioned.
- [ ] Update contracts and handoffs without deleting or rewriting historical entries; append one milestone sentence to the project handoff.
- [ ] Record the exact branch, commits, verification results, live-Dify deployment status, database impact, mobile dependency, and remaining risks.
- [ ] Run documentation tests and `git diff --check`.
- [ ] Commit with `docs: hand off example grammar highlights`.

### Task 9: Full verification and Dify deployment handoff

**Files:**
- Modify only files needed to fix regressions found by verification.

**Interfaces:**
- Produces: a clean, reviewable feature branch ready for backend-control integration.

- [ ] Run the complete Python suite with the repository's Python 3.12 environment.
- [ ] Run `node --test frontend/tests/*.test.js`.
- [ ] Run the existing PowerShell page/contract smoke tests that are available in the environment.
- [ ] Run `git diff --check`, inspect `git status`, and verify no credentials, generated runtime data, or unrelated files are included.
- [ ] Confirm repository Dify YAML contains the final prompt contract. If live Dify access is not available, explicitly mark live import/publish and real-envelope validation as a user deployment step rather than claiming completion.
- [ ] Review the whole branch against the design, fix any gap, and commit verification-only corrections if necessary.
