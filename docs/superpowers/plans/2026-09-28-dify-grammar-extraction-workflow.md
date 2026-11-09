# Dify Grammar Extraction Workflow Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build and accept a local Dify workflow that turns one ordinary-PDF intermediate JSON file into a Schema-valid, downloadable Japanese grammar-card JSON using `deepseek-flash`.

**Architecture:** Dify orchestrates upload, chunk iteration, DeepSeek extraction, one repair attempt, branching, and result presentation. A local FastAPI service reuses the existing Python contracts for preparation, candidate checking, deterministic IDs, deduplication, final Schema validation, and temporary result downloads; Dify reaches it through `host.docker.internal`.

**Tech Stack:** Python 3.12, FastAPI, Uvicorn, jsonschema 4.x, pytest/unittest, PowerShell, local Dify 1.17.1, DeepSeek `deepseek-flash`, Dify DSL YAML

**Spec:** `docs/superpowers/specs/2026-09-28-dify-grammar-extraction-workflow-design.md`

## Global Constraints

- MVP accepts one intermediate `.json` produced from one ordinary-PDF lesson.
- Model name is exactly `deepseek-flash`; model output is candidate JSON and never supplies final IDs.
- Each chunk receives at most one repair call after an invalid first response.
- Any chunk still invalid after repair fails the entire run and produces no official result download.
- Final IDs use the existing deterministic `card_[0-9a-f]{12}` algorithm.
- Identical cross-chunk candidates merge; unresolved conflicts remain in final JSON as `needs_review` and appear in a separate review list.
- Final output must pass `schemas/grammar-card-v1.schema.json` before a download is exposed.
- Dify reaches the host service through `host.docker.internal`; its port comes from configuration rather than being embedded in code.
- Logs contain counts, states, JSON paths, and short errors only—never textbook text, complete prompts/responses, credentials, or API keys.
- Runtime inputs, generated results, and Dify secrets remain in Git-ignored locations.
- First acceptance requires complete coverage of an operator-written grammar-title checklist and no invented textbook content.

## Review Focus

- A valid JSON file with an unsupported `document.type` must fail in `prepare` before any model call; Task 3 adds the API test.
- A single grammar block longer than the configured limit must split without losing its title/source context; Task 2 adds the chunking test.
- A model response wrapped in Markdown or containing a fabricated final `id` must be rejected with a precise JSON path/message; Task 4 adds the candidate tests.
- Two apparent duplicates with conflicting meanings must not silently discard either claim; Task 5 adds the `needs_review` merge test.
- A failed final Schema validation must not leave a downloadable official result behind; Task 6 adds the storage/API test.

---

## File Structure

New and changed files are divided by responsibility:

- `src/omedetou_cards/workflow_models.py`: typed workflow request/result records and structured errors.
- `src/omedetou_cards/chunking.py`: deterministic semantic chunk construction only.
- `src/omedetou_cards/candidate.py`: model candidate parsing and validation only.
- `src/omedetou_cards/finalize.py`: deduplication, conflict marking, stable IDs, and final document assembly.
- `src/omedetou_cards/result_store.py`: temporary local result persistence and retrieval only.
- `src/omedetou_cards/api.py`: FastAPI transport layer; delegates all domain behavior.
- `src/omedetou_cards/logging_config.py`: metadata-only structured logging and content redaction.
- `prompts/grammar-card-candidate-v1.md`: exact DeepSeek candidate extraction instructions.
- `prompts/grammar-card-repair-v1.md`: exact one-attempt repair instructions.
- `dify/grammar-card-extraction-v1.yml`: exported, version-controlled Dify workflow DSL without secrets.
- `infra/workflow/env.example`: local workflow-service configuration contract.
- `scripts/workflow/start-api.ps1`: local service launcher.
- `scripts/workflow/smoke.ps1`: service health and host-access smoke checks.
- `tests/cards/`: focused unit tests for each domain module.
- `tests/workflow/`: API, prompt, DSL, logging, and integration tests.
- `docs/dify-grammar-workflow-operator-guide.md`: non-technical start/run/failure instructions.
- `docs/grammar-workflow-mvp-acceptance.md`: recorded first-stage acceptance evidence.

## Task 1: Workflow Contracts and Dependencies

**Files:**
- Modify: `pyproject.toml`
- Create: `src/omedetou_cards/workflow_models.py`
- Create: `tests/cards/test_workflow_models.py`

**Interfaces:**
- Consumes: existing `ExtractionEnvelope.to_dict()` shape from `src/omedetou_cards/envelope.py`.
- Produces: `WorkflowError(path: str, message: str)`, `WorkflowChunk(chunk_id: str, index: int, source: dict, text: str, warnings: list[str])`, and JSON-safe `to_dict()` methods used by Tasks 2–7.

- [ ] **Step 1: Add failing record-serialization tests**

Create tests asserting `WorkflowError("cards[0].id", "不允许")` serializes to exactly `{"path": "cards[0].id", "message": "不允许"}`, and a `WorkflowChunk` preserves `chunk_id`, one-based `index`, source, text, and warnings.

- [ ] **Step 2: Run the focused tests and confirm failure**

Run: `python -m unittest tests.cards.test_workflow_models -v`  
Expected: FAIL because `omedetou_cards.workflow_models` does not exist.

- [ ] **Step 3: Define the records and runtime dependencies**

Add frozen dataclasses with `to_dict()` in `workflow_models.py`. Add exact compatible dependency ranges `fastapi>=0.115,<1`, `uvicorn>=0.34,<1`, and `python-multipart>=0.0.20,<1` to `pyproject.toml`; keep the existing Python and jsonschema constraints.

- [ ] **Step 4: Run tests and package import checks**

Run: `python -m unittest tests.cards.test_workflow_models -v`  
Expected: PASS.

Run: `python -c "import fastapi, uvicorn, multipart"`  
Expected: exit code 0 after installing the project dependencies in the worktree environment.

- [ ] **Step 5: Commit the contract**

```powershell
git add pyproject.toml src/omedetou_cards/workflow_models.py tests/cards/test_workflow_models.py
git commit -m "feat: define workflow service contracts"
```

## Task 2: Semantic Chunk Preparation

**Files:**
- Create: `src/omedetou_cards/chunking.py`
- Create: `tests/cards/test_chunking.py`
- Create: `tests/cards/fixtures/ordinary-pdf-envelope.json`

**Interfaces:**
- Consumes: intermediate envelope dictionary with `envelope_version`, `document`, `extraction_method`, `blocks`, and `warnings`.
- Produces: `prepare_chunks(envelope: dict, max_chars: int) -> tuple[dict, list[WorkflowChunk]]`.

- [ ] **Step 1: Write failing tests for ordinary semantic sections**

Add tests named `test_prepare_chunks_keeps_grammar_heading_with_body`, `test_prepare_chunks_preserves_source_and_order`, and `test_prepare_chunks_rejects_empty_blocks`. Assert IDs are `chunk_0001`, `chunk_0002`, indices are one-based, and the returned document is unchanged.

- [ ] **Step 2: Add the uncovered overlong-block test**

Add `test_overlong_block_repeats_heading_and_source_context`. Use a block longer than `max_chars=80`; assert every produced chunk is at most the documented tolerance, every continuation contains the grammar heading, no sentence text is lost, and all chunks retain identical source metadata.

- [ ] **Step 3: Run chunking tests and confirm failure**

Run: `python -m unittest tests.cards.test_chunking -v`  
Expected: FAIL because `prepare_chunks` is unavailable.

- [ ] **Step 4: Implement `prepare_chunks`**

Implement `prepare_chunks(envelope: dict, max_chars: int) -> tuple[dict, list[WorkflowChunk]]` in `chunking.py`. Validate envelope version, supported ordinary-PDF metadata, extraction method, and nonempty block text; prefer existing block/path boundaries, then split overlong text at blank lines, sentence punctuation, or line boundaries in that order. Repeat the heading/path context for continuation chunks without duplicating source content in the reconstructed text.

- [ ] **Step 5: Run focused and existing adapter tests**

Run: `python -m unittest tests.cards.test_chunking tests.cards.test_mineru_markdown -v`  
Expected: PASS.

- [ ] **Step 6: Commit semantic preparation**

```powershell
git add src/omedetou_cards/chunking.py tests/cards/test_chunking.py tests/cards/fixtures/ordinary-pdf-envelope.json
git commit -m "feat: prepare semantic workflow chunks"
```

## Task 3: Prepare API and Metadata-Only Logging

**Files:**
- Create: `src/omedetou_cards/logging_config.py`
- Create: `src/omedetou_cards/api.py`
- Create: `tests/workflow/__init__.py`
- Create: `tests/workflow/test_prepare_api.py`
- Create: `tests/workflow/test_logging.py`
- Modify: `.gitignore`

**Interfaces:**
- Consumes: `prepare_chunks(envelope: dict, max_chars: int)` from Task 2.
- Produces: FastAPI `app`, `POST /v1/workflow/prepare`, and `GET /health`; prepare success returns `run_id`, `document`, `chunks`, and `stats.chunk_count`.

- [ ] **Step 1: Write failing prepare endpoint tests**

Using `fastapi.testclient.TestClient`, assert a valid fixture returns HTTP 200 and ordered chunks; malformed JSON returns 400; empty blocks returns 422; unsupported `document.type: xmind` returns 422 before any downstream action.

- [ ] **Step 2: Write failing logging-redaction tests**

Add `test_prepare_logs_metadata_not_textbook_content`. Capture logs while posting a fixture containing a unique secret-like textbook sentence; assert the run ID, stage, and chunk count appear, while the sentence, request body, and credential-shaped values do not.

- [ ] **Step 3: Run API tests and confirm failure**

Run: `python -m unittest tests.workflow.test_prepare_api tests.workflow.test_logging -v`  
Expected: FAIL because `api.py` and logging configuration do not exist.

- [ ] **Step 4: Implement logging helpers**

Implement `configure_logging() -> None` and `log_event(stage: str, run_id: str, **metadata: int | str | bool) -> None`. Reject metadata keys named `text`, `prompt`, `response`, `content`, `api_key`, or `authorization`; do not stringify arbitrary request objects.

- [ ] **Step 5: Implement health and prepare routes**

Create `app = FastAPI(...)`, `GET /health`, and `POST /v1/workflow/prepare`. Accept the intermediate file as multipart upload, limit input size using `OMEDETOU_WORKFLOW_MAX_UPLOAD_BYTES`, parse UTF-8 JSON, call Task 2, and map input failures to structured `detail.errors` without echoing content.

- [ ] **Step 6: Keep runtime data ignored**

Add only narrowly scoped runtime paths if the existing `output/` and `logs/` patterns do not already cover `output/workflow/` and `logs/workflow/`; do not ignore `dify/`, prompts, tests, or operator documentation.

- [ ] **Step 7: Run focused API tests**

Run: `python -m unittest tests.workflow.test_prepare_api tests.workflow.test_logging -v`  
Expected: PASS.

- [ ] **Step 8: Commit the first runnable service slice**

```powershell
git add .gitignore src/omedetou_cards/api.py src/omedetou_cards/logging_config.py tests/workflow
git commit -m "feat: expose workflow prepare API"
```

## Task 4: Candidate Contract, Prompts, and Repair Check

**Files:**
- Create: `src/omedetou_cards/candidate.py`
- Create: `prompts/grammar-card-candidate-v1.md`
- Create: `prompts/grammar-card-repair-v1.md`
- Create: `tests/cards/test_candidate.py`
- Create: `tests/workflow/test_candidate_api.py`
- Create: `tests/workflow/test_workflow_prompts.py`
- Modify: `src/omedetou_cards/api.py`

**Interfaces:**
- Consumes: raw model output string plus expected `chunk_id`.
- Produces: `check_candidate(raw_output: str, expected_chunk_id: str) -> tuple[dict | None, list[WorkflowError]]` and `POST /v1/workflow/check-candidate` returning `valid`, normalized `candidate` on success, or `errors` on failure.

- [ ] **Step 1: Write failing pure candidate-validation tests**

Cover valid candidate JSON, Markdown-fenced output, explanatory prefix/suffix, wrong `chunk_id`, forbidden `id`, forbidden top-level final-document fields, unknown properties, missing fixed nullable/array fields, empty meaning, unsupported source value, and `needs_review` with empty issues. Assert errors include exact machine-usable paths.

- [ ] **Step 2: Write prompt contract tests**

Assert the extraction prompt names `deepseek-flash` only as a workflow setting, requires pure candidate JSON, forbids final IDs and invention, and defines every candidate field. Assert the repair prompt says “只修正列出的错误”, accepts the exact error list, and forbids adding source-absent knowledge.

- [ ] **Step 3: Write failing candidate endpoint tests**

Assert valid input returns 200 with `valid: true`; invalid raw output returns 200 with `valid: false` and precise errors; request content never appears in logs.

- [ ] **Step 4: Run candidate and prompt tests to confirm failure**

Run: `python -m unittest tests.cards.test_candidate tests.workflow.test_candidate_api tests.workflow.test_workflow_prompts -v`  
Expected: FAIL because the module, prompts, and route are missing.

- [ ] **Step 5: Implement strict candidate checking**

Implement exact JSON parsing with no fence stripping, a candidate-only JSON Schema kept private to `candidate.py`, and deterministic sorting of `WorkflowError` by path/message. Do not silently fill missing fields because repair must see the actual contract error.

- [ ] **Step 6: Add the candidate route and versioned prompts**

Add `POST /v1/workflow/check-candidate` to `api.py`. Write both prompts in Chinese and keep textbook content represented by Dify variables rather than examples copied from real source material.

- [ ] **Step 7: Run focused tests**

Run: `python -m unittest tests.cards.test_candidate tests.workflow.test_candidate_api tests.workflow.test_workflow_prompts -v`  
Expected: PASS.

- [ ] **Step 8: Commit candidate validation and prompts**

```powershell
git add src/omedetou_cards/candidate.py src/omedetou_cards/api.py prompts/grammar-card-candidate-v1.md prompts/grammar-card-repair-v1.md tests/cards/test_candidate.py tests/workflow/test_candidate_api.py tests/workflow/test_workflow_prompts.py
git commit -m "feat: validate model candidate batches"
```

## Task 5: Finalization, Stable IDs, and Conflict Handling

**Files:**
- Create: `src/omedetou_cards/finalize.py`
- Create: `tests/cards/test_finalize.py`
- Create: `tests/workflow/test_finalize_api.py`
- Modify: `src/omedetou_cards/api.py`

**Interfaces:**
- Consumes: document metadata and a list of already validated candidate dictionaries from Task 4.
- Produces: `finalize_document(document: dict, candidates: list[dict], generated_at: str) -> tuple[dict, dict]`; second item contains `duplicate_merged`, `conflict_count`, and `review_items`. Exposes `POST /v1/workflow/finalize`.

- [ ] **Step 1: Write failing stable-ID and identical-duplicate tests**

Assert candidate order and variant order do not change output IDs; identical duplicates become one card; `duplicate_merged` increments; the generated card uses the existing `build_card_id()` rather than a model value.

- [ ] **Step 2: Write failing subset and conflict tests**

Assert a noncontradictory subset keeps the more complete card. Assert conflicting meanings do not silently select one: the output card is `needs_review`, `issues` names `meaning` and both chunk IDs, and `review_items` contains ID, grammar, source display, and issues.

- [ ] **Step 3: Write failing uncertain-identity test**

For normalized grammar names that are close but not equal and lack explicit shared variants, assert they remain separate and both receive a concrete `needs_review` issue rather than being forcibly merged.

- [ ] **Step 4: Write finalize endpoint tests**

Assert invalid/unvalidated candidate shapes return 422, successful response contains document, stats, and review items, and no full candidate content is logged.

- [ ] **Step 5: Run tests and confirm failure**

Run: `python -m unittest tests.cards.test_finalize tests.workflow.test_finalize_api -v`  
Expected: FAIL because finalization is absent.

- [ ] **Step 6: Implement finalization**

Implement deterministic identity grouping from normalized document/source, grammar, and variants. Merge only field-equal or noncontradictory subset values; attach conflict issues without inventing a replacement. Set top-level `schema_version: "1.0"` and use the supplied timezone-aware `generated_at` so tests remain deterministic.

- [ ] **Step 7: Add finalize route**

The route rechecks every candidate through Task 4 before calling finalization. It generates the current timezone-aware timestamp server-side and rejects empty candidate batches only when the prepared document contained nonempty chunks.

- [ ] **Step 8: Run focused and existing ID tests**

Run: `python -m unittest tests.cards.test_ids tests.cards.test_finalize tests.workflow.test_finalize_api -v`  
Expected: PASS.

- [ ] **Step 9: Commit finalization**

```powershell
git add src/omedetou_cards/finalize.py src/omedetou_cards/api.py tests/cards/test_finalize.py tests/workflow/test_finalize_api.py
git commit -m "feat: finalize and merge grammar cards"
```

## Task 6: Final Validation and Temporary Downloads

**Files:**
- Create: `src/omedetou_cards/result_store.py`
- Create: `tests/cards/test_result_store.py`
- Create: `tests/workflow/test_validate_api.py`
- Modify: `src/omedetou_cards/api.py`

**Interfaces:**
- Consumes: final document from Task 5 and existing `validate_document(data: dict) -> None`.
- Produces: `ResultStore(root: Path, ttl_seconds: int)`, `POST /v1/workflow/validate`, and `GET /v1/results/{result_id}`.

- [ ] **Step 1: Write failing result-store tests**

Assert result IDs are unpredictable URL-safe values, saved files live below the configured ignored root, retrieval returns exact UTF-8 JSON, expired files return no result, and path traversal strings cannot select files.

- [ ] **Step 2: Write failing validate/download API tests**

Assert a Schema-valid document returns `valid: true`, stats, review list, and a working download URL. Assert an invalid document returns `valid: false` with JSON paths and no `result_id`/`download_url`.

- [ ] **Step 3: Add the no-leftover regression test**

Snapshot the result directory, post a final document that fails Schema validation, then assert the directory remains unchanged and no official result can be downloaded.

- [ ] **Step 4: Run tests and confirm failure**

Run: `python -m unittest tests.cards.test_result_store tests.workflow.test_validate_api -v`  
Expected: FAIL because storage and routes are missing.

- [ ] **Step 5: Implement temporary result storage**

Implement `save(document: dict) -> str`, `load(result_id: str) -> Path | None`, and `purge_expired(now: float | None = None) -> int`. Use atomic replace within the configured root, a cryptographically random ID, and TTL from `OMEDETOU_WORKFLOW_RESULT_TTL_SECONDS`.

- [ ] **Step 6: Implement validation and download routes**

Convert jsonschema errors into sorted `{path, message}` entries. Call `ResultStore.save()` only after `validate_document()` succeeds. Return downloads with `application/json`, UTF-8 filename metadata, and no-store cache headers.

- [ ] **Step 7: Run focused and existing Schema tests**

Run: `python -m unittest tests.cards.test_schema tests.cards.test_result_store tests.workflow.test_validate_api -v`  
Expected: PASS.

- [ ] **Step 8: Commit validated result delivery**

```powershell
git add src/omedetou_cards/result_store.py src/omedetou_cards/api.py tests/cards/test_result_store.py tests/workflow/test_validate_api.py
git commit -m "feat: validate and serve workflow results"
```

## Task 7: Local Service Configuration and Startup

**Files:**
- Create: `infra/workflow/env.example`
- Create: `scripts/workflow/start-api.ps1`
- Create: `scripts/workflow/smoke.ps1`
- Create: `tests/workflow-startup-contract.ps1`
- Modify: `README.md`

**Interfaces:**
- Consumes: `omedetou_cards.api:app` from Tasks 3–6.
- Produces: repeatable local launch on a configurable host/port and a smoke check usable before opening Dify.

- [ ] **Step 1: Write a failing PowerShell startup contract test**

Assert the example environment defines `OMEDETOU_WORKFLOW_HOST=0.0.0.0`, a configurable non-Dify port, upload limit, chunk size, result root, and TTL; the launcher invokes the worktree Python with `uvicorn omedetou_cards.api:app`; no secret or textbook path is embedded.

- [ ] **Step 2: Run the contract test and confirm failure**

Run: `pwsh -NoProfile -File tests/workflow-startup-contract.ps1`  
Expected: FAIL because the configuration and launcher are absent.

- [ ] **Step 3: Add example configuration and safe launcher**

The launcher loads a local ignored `.env` if present, validates port/root values, creates only the exact result/log directories, and starts Uvicorn. It must not expose the service beyond what Dify needs without documenting the Windows firewall implication.

- [ ] **Step 4: Add smoke check and README entry**

The smoke script calls `/health` from Windows and prints the exact `host.docker.internal` URL to configure in Dify. Add concise README links to the service launcher and operator guide location.

- [ ] **Step 5: Run contract and live health checks**

Run: `pwsh -NoProfile -File tests/workflow-startup-contract.ps1`  
Expected: PASS.

Start the service in an isolated terminal, then run: `pwsh -NoProfile -File scripts/workflow/smoke.ps1`  
Expected: PASS with HTTP 200 and no credentials in output.

- [ ] **Step 6: Commit local operations support**

```powershell
git add infra/workflow/env.example scripts/workflow/start-api.ps1 scripts/workflow/smoke.ps1 tests/workflow-startup-contract.ps1 README.md
git commit -m "chore: add workflow service launcher"
```

## Task 8: Dify Workflow Assembly and DSL Contract

**Files:**
- Create: `dify/grammar-card-extraction-v1.yml`
- Create: `tests/workflow/test_dify_dsl.py`
- Create: `docs/dify-grammar-workflow-operator-guide.md`

**Interfaces:**
- Consumes: all four local API routes, two versioned prompts, Dify DeepSeek provider configuration, and model `deepseek-flash`.
- Produces: importable Dify workflow with upload → prepare → iteration → extract/check → conditional single repair/check → aggregate/fail → finalize → validate → success/failure output.

- [ ] **Step 1: Write failing DSL contract tests**

Parse the exported YAML and assert it contains exactly one file input, HTTP calls for prepare/check/finalize/validate, an iteration node, extraction and repair LLM nodes using `deepseek-flash`, a condition preventing a second repair, explicit failure outputs, and success outputs for download URL, stats, and review items. Assert no API keys, localhost-only URLs, textbook text, or administrator credentials occur.

- [ ] **Step 2: Run DSL tests and confirm failure**

Run: `python -m unittest tests.workflow.test_dify_dsl -v`  
Expected: FAIL because the exported workflow is absent.

- [ ] **Step 3: Assemble the workflow in local Dify**

Create a Workflow app in the local Dify UI. Configure the nodes and variable mappings exactly as the spec flow states. Load prompt text from the versioned prompt files, select the already configured DeepSeek provider and `deepseek-flash`, use the configured `host.docker.internal` service URL, and ensure the repair branch cannot loop.

- [ ] **Step 4: Test Dify with synthetic success and failure fixtures**

Run once with a small valid ordinary-PDF envelope and assert a downloadable Schema-valid result. Run once with an intentionally unrepairable candidate condition and assert the failure output has chunk/path/reason and no official download.

- [ ] **Step 5: Export and sanitize the Dify DSL**

Export from local Dify to `dify/grammar-card-extraction-v1.yml`. Replace machine-specific nonsecret service port with the documented environment placeholder mechanism supported by Dify, preserve node IDs and edges, and remove any credential binding that the importer should recreate locally.

- [ ] **Step 6: Write the non-technical operator guide**

Document: start Docker Desktop and Dify, start the local workflow service, verify health, open the workflow, upload intermediate JSON, run, download, interpret `needs_review`, and diagnose “local service unavailable”, “DeepSeek failed”, and “repair failed”.

- [ ] **Step 7: Run DSL and repository tests**

Run: `python -m unittest tests.workflow.test_dify_dsl -v`  
Expected: PASS.

Run: `python -m unittest discover -s tests -p "test_*.py" -v`  
Expected: all Python tests PASS.

- [ ] **Step 8: Commit the Dify workflow**

```powershell
git add dify/grammar-card-extraction-v1.yml tests/workflow/test_dify_dsl.py docs/dify-grammar-workflow-operator-guide.md
git commit -m "feat: add Dify grammar extraction workflow"
```

## Task 9: First-Stage Real PDF Acceptance

**Files:**
- Create: `tests/workflow/fixtures/ordinary-pdf-acceptance-checklist.json`
- Create: `docs/grammar-workflow-mvp-acceptance.md`
- Modify only if defects are found: files owned by Tasks 2–8, with a regression test in the owning task's test file first.

**Interfaces:**
- Consumes: one existing ordinary-PDF lesson intermediate JSON from ignored local output and the running local Dify workflow.
- Produces: reproducible acceptance evidence without committing the textbook text or generated full result.

- [ ] **Step 1: Select and record the acceptance source without copying content**

Choose one ordinary-PDF lesson that already has an intermediate JSON. Record only a non-sensitive document label, source file hash, intermediate file hash, extraction method, run date, and operator in the acceptance document.

- [ ] **Step 2: Build the explicit-title checklist**

Manually inspect the source/intermediate material and create `ordinary-pdf-acceptance-checklist.json` containing normalized grammar titles only, plus a count. Do not include meanings, examples, or textbook paragraphs.

- [ ] **Step 3: Run the workflow end to end**

Start Dify and the local service, upload the ignored intermediate JSON, run the workflow, and download the final JSON into ignored `output/workflow/acceptance/`.

- [ ] **Step 4: Validate the downloaded artifact independently**

Run: `python -m omedetou_cards.cli validate output/workflow/acceptance/<result>.json`  
Expected: `校验通过` and exit code 0.

- [ ] **Step 5: Check title completeness**

Compare normalized `cards[*].content.grammar` plus variants against the checklist. Expected: every explicit checklist title is represented; record any extra title for source review rather than automatically accepting it.

- [ ] **Step 6: Perform the no-invention audit**

For every card, trace grammar, meaning, connection, collocations, example, translation, notes, and variants back to the ignored intermediate material. Expected: every non-null/nonempty value has source support; uncertain values are `needs_review` with concrete issues.

- [ ] **Step 7: Record acceptance evidence**

In `docs/grammar-workflow-mvp-acceptance.md`, record hashes, counts, Schema result, checklist coverage, repair count, duplicate merge count, review count, no-invention audit result, and any defects. Do not paste textbook content, prompts, model responses, API keys, or the final full JSON.

- [ ] **Step 8: Run the complete regression suite**

Run: `python -m unittest discover -s tests -p "test_*.py" -v`  
Expected: all Python tests PASS.

Run: `Get-ChildItem tests -Filter '*.ps1' | ForEach-Object { pwsh -NoProfile -File $_.FullName; if ($LASTEXITCODE -ne 0) { throw "Failed: $($_.Name)" } }`  
Expected: all PowerShell tests exit 0.

Run: `git diff --check`  
Expected: no output and exit code 0.

- [ ] **Step 9: Commit acceptance evidence**

```powershell
git add tests/workflow/fixtures/ordinary-pdf-acceptance-checklist.json docs/grammar-workflow-mvp-acceptance.md
git commit -m "test: accept first Dify grammar workflow"
```

## Task 10: Whole-Branch Review and Handoff

**Files:**
- Review: every file changed by Tasks 1–9
- Modify: only files required to fix review findings, always with a regression test

**Interfaces:**
- Consumes: completed implementation and acceptance evidence.
- Produces: reviewed branch ready for the user's chosen integration path.

- [ ] **Step 1: Request a whole-branch code review**

Review against the design spec, this plan, API privacy boundaries, one-repair guarantee, Dify graph edges, deterministic IDs, and the recorded acceptance evidence.

- [ ] **Step 2: Fix confirmed findings test-first**

For each finding, add a failing regression test in the owning task's test file, run it to confirm failure, implement the minimal correction, and rerun the focused test.

- [ ] **Step 3: Repeat the full verification**

Run both complete suites and `git diff --check` using the Task 9 commands. Expected: all pass.

- [ ] **Step 4: Confirm the worktree is clean and summarize the handoff**

Run: `git status --short --branch`  
Expected: the `dify-local` branch has no uncommitted changes. Report the Dify URL, local service start command, workflow name, acceptance source label, result counts, and any remaining `needs_review` items without exposing source text.

