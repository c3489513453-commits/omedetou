# Dify Scanned Page Context Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make the local Dify workflow consume `ExtractionEnvelope 1.1`, preserve authoritative page/level metadata, and export either Schema 1.0 cards or clearly separated review candidates without asking the model to guess source facts.

**Architecture:** Dify/DeepSeek extracts semantic card fields from page-aware blocks. A deterministic local Python postprocessor owns source inheritance, cross-page provenance, stable IDs, display text, candidate gating, and final Schema validation. The model's page or level claims are ignored in favor of envelope metadata.

**Tech Stack:** Local Dify workflow DSL, DeepSeek chat model, Python 3.12 postprocessor, existing `omedetou_cards` schema/source/ID modules, Python `unittest`.

**Prerequisite:** Complete the producer plan `docs/superpowers/plans/2026-10-03-scanned-pdf-page-metadata.md` through Envelope 1.1 assembly, or use the contract fixture defined in Task 1.

**Spec:** `docs/superpowers/specs/2026-10-03-scanned-pdf-page-metadata-design.md`

## Global Constraints

- The model extracts grammar semantics; it does not create, repair, or override N level, printed page, PDF page, IDs, or `source.display`.
- Three source types keep one workflow entry and one envelope contract.
- `source.page` comes from the first grammar-title block's `printed_page`, never from `pdf_page`.
- An `inferred` page forces `needs_review` and at least one review issue.
- An `unresolved` page produces a candidate artifact with `source.page: null`; it must not be written to the formal final-card directory.
- Cross-page examples and notes may join the title card, while the title's first page remains the canonical source page.
- Final frontend/backend consumers continue receiving unchanged Grammar Card JSON Schema 1.0.
- No API keys, local Dify volumes, book content, or real model response payloads enter Git.

## Review Focus

- Prompt injection or model output cannot alter authoritative source metadata.
- One grammar with variants remains one card; distinct meanings remain `usages` within that card.
- A first-page continuation without a grammar heading is not emitted as a standalone formal card.
- Candidate and final output directories are mechanically separated.
- Ordinary PDF and XMind regression fixtures continue to export valid cards.

---

## Expected Worktree and Files

Execute this plan in the Dify integration worktree (currently `D:\02日语\おめでどう\.worktrees\dify-local`) after confirming its branch state.

- Dify workflow DSL file already used by that worktree — update input contract and extraction prompt.
- Existing workflow export/postprocessing script — add deterministic source-context resolution.
- Existing workflow tests — add Envelope 1.1 scanned/ordinary/XMind fixtures.
- `prompts/grammar-card-extraction-v1.md` — clarify semantic-only model responsibilities.
- `docs/project-complete-handoff-2026-09-29.md` — record verified integration results after completion.

Before implementation, locate the exact current paths with `rg --files` and substitute them in the task notes; do not create a duplicate workflow stack if equivalent files already exist.

### Task 1: Freeze Envelope 1.1 consumer fixtures

**Files:**
- Create: a synthetic scanned Envelope 1.1 fixture in the existing workflow fixture directory.
- Create: synthetic ordinary-PDF and XMind Envelope 1.1 regression fixtures.
- Modify: the existing workflow contract test module.

**Interfaces:**
- Input block fixed keys: `kind`, `text`, `path`, `source_context`.
- Scanned fixture includes `detected`, `inferred`, and `unresolved` page cases plus a cross-page grammar.

- [ ] **Step 1: Write failing contract tests**

Assert that all three document types are accepted, malformed `source_context` is rejected before calling Dify, and a 1.0 envelope receives an explicit migration error instead of silent interpretation.

- [ ] **Step 2: Run the focused workflow tests and verify failure**

Run the worktree's existing workflow test command.
Expected: FAIL because 1.1 source context is not yet consumed.

- [ ] **Step 3: Add minimal copyright-safe fixtures**

Use invented grammar labels and sentences. Keep page evidence structurally realistic but unrelated to the book text.

- [ ] **Step 4: Implement input validation at the workflow boundary**

Reject missing fixed keys and invalid status/level/page types before model invocation. Return a Chinese actionable error identifying the failing block index.

- [ ] **Step 5: Run the focused tests**

Expected: PASS.

### Task 2: Restrict the Dify prompt to semantic extraction

**Files:**
- Modify: current Dify workflow DSL.
- Modify: `prompts/grammar-card-extraction-v1.md` if this is the source prompt.
- Modify: prompt/static tests in the Dify worktree.

**Interfaces:**
- Model output includes grammar, variants, usages, source block indexes, and semantic warnings.
- Model output does not own final `id`, `source`, `source.display`, or publication status.

- [ ] **Step 1: Write failing prompt-contract tests**

Assert the prompt instructs the model to cite source block indexes, choose the first example only, ignore conjugation/summary tables, merge variants, keep distinct usages, and never infer source level/page.

- [ ] **Step 2: Run the prompt tests and verify failure**

Expected: FAIL on missing 1.1 rules.

- [ ] **Step 3: Update workflow variables and prompt text**

Pass the envelope or a lossless block representation. Keep `source_context` available to the postprocessor even if the model sees a trimmed semantic view.

- [ ] **Step 4: Keep source ownership explicit**

If the model emits page, level, ID, or display fields anyway, discard them in postprocessing and attach a diagnostic warning rather than trusting them.

- [ ] **Step 5: Export/import the updated workflow and run static tests**

Expected: Dify accepts the DSL; tests PASS; no secret values appear in the export.

### Task 3: Resolve title-block provenance deterministically

**Files:**
- Modify: existing workflow export/postprocessing script.
- Modify: workflow postprocessor tests.

**Interfaces:**
- `resolve_card_context(model_card, envelope) -> ResolvedCardContext`.
- The model card references one title block and zero or more supporting block indexes.
- `ResolvedCardContext` records canonical title page plus supporting PDF/printed pages for audit only.

- [ ] **Step 1: Write failing provenance tests**

Cover a same-page card, cross-page example, first-range-page continuation, nonexistent block indexes, duplicate indexes, and a model attempt to override level/page.

- [ ] **Step 2: Run focused tests and verify failure**

Expected: FAIL.

- [ ] **Step 3: Implement exact source inheritance**

Use the title block's `level`, `printed_page`, and detection status. Retain supporting page references in the candidate/audit payload, not in final Schema 1.0.

- [ ] **Step 4: Implement continuation handling**

Do not create a formal card when no title block exists within the supplied range. Preserve the fragment and warning for manual inspection.

- [ ] **Step 5: Run focused tests**

Expected: PASS.

### Task 4: Separate formal cards from review candidates

**Files:**
- Modify: existing workflow export/postprocessing script.
- Modify: workflow postprocessor tests.

**Interfaces:**
- Detected/confirmed with complete required fields may enter final validation.
- Inferred produces a Schema-valid card with `review.status = needs_review` and a non-empty issue list.
- Unresolved produces a candidate record with nullable page and full audit context, stored outside the formal final directory.

- [ ] **Step 1: Write failing gating tests**

Cover all four detection states, semantic missing fields, conflicting range warnings, and a mixed batch containing both valid and unresolved cards.

- [ ] **Step 2: Run focused tests and verify failure**

Expected: FAIL.

- [ ] **Step 3: Implement review issue mapping**

Use stable machine-readable issue codes plus Chinese descriptions. Never drop existing model warnings; distinguish semantic issues from source-page issues.

- [ ] **Step 4: Implement output separation**

Write formal documents only after Schema 1.0 validation. Write candidates to the review import location with the envelope fingerprint and page-image references.

- [ ] **Step 5: Run focused tests**

Expected: PASS, and no unresolved record appears in final output.

### Task 5: Build final source metadata and stable IDs locally

**Files:**
- Modify: existing workflow export/postprocessing script.
- Reuse: `src/omedetou_cards/source.py` and `src/omedetou_cards/ids.py`.
- Modify: integration tests.

**Interfaces:**
- Scanned display format: `<N等级>语法第<教材印刷页码>页`.
- Stable ID uses canonical local rules after grammar, variants, usages, and source are normalized.

- [ ] **Step 1: Write failing source/ID integration tests**

Assert PDF page 25 with printed page 5 becomes `source.page = 5`; page 25 never leaks into display; reordered variants do not change ID; different printed pages or documents remain distinguishable according to the current ID contract.

- [ ] **Step 2: Run focused tests and verify failure**

Expected: FAIL.

- [ ] **Step 3: Reuse canonical source and ID builders**

Do not duplicate formatting rules inside the Dify DSL or ad hoc scripts. Extend the canonical modules only if the existing interfaces cannot express scanned review candidates.

- [ ] **Step 4: Validate only final artifacts**

Run the existing Schema 1.0 validator after all local fields are assembled. Candidate artifacts use their own explicit contract and are not mislabeled as Schema 1.0.

- [ ] **Step 5: Run integration tests**

Expected: PASS.

### Task 6: End-to-end local Dify verification

**Files:**
- Modify: existing Dify runbook with operator steps.
- Modify: `docs/project-complete-handoff-2026-09-29.md` only after verified results exist.
- Do not commit: API keys, source book text, full real responses, Dify volumes, or generated page images.

- [ ] **Step 1: Confirm local Dify and DeepSeek connectivity**

Use a minimal non-book test input first. Do not begin a large OCR/model run if provider credentials or workflow import is unhealthy.

- [ ] **Step 2: Run one detected-page synthetic envelope**

Expected: one valid Schema 1.0 card with inherited level/page and locally generated display/ID.

- [ ] **Step 3: Run inferred and unresolved synthetic cases**

Expected: inferred enters `needs_review`; unresolved enters candidates only.

- [ ] **Step 4: Run a small current no-watermark book sample**

Compare the card's source page with the preprocessing evidence image. Record only counts, page/status results, and redacted diagnostics in Git.

- [ ] **Step 5: Run all Dify-worktree tests and final-card validation**

Run the worktree's full test commands and `git diff --check`.
Expected: ordinary PDF, XMind, and scanned cases all pass; no secrets or source content are staged.

- [ ] **Step 6: Request review before merging the Dify branch**

Review source authority, candidate separation, backward compatibility, DSL importability, and absence of credentials.
