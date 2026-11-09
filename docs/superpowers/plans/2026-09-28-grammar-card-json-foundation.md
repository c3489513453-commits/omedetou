# Grammar Card JSON Foundation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build and verify the local JSON 1.0 contract, source adapters, stable card IDs, and extraction prompt that will later be connected to Dify.

**Architecture:** A small Python package owns the versioned JSON Schema, strict validation, stable IDs, source metadata, and XMind-to-intermediate conversion. Existing MinerU Markdown and direct XMind trees are converted into a common extraction envelope; an external language-model step will later turn that envelope into final cards. This plan deliberately stops before local Dify installation and API calls so the data contract can be tested independently.

**Tech Stack:** Python 3.12, `jsonschema` 4.x, Python standard library (`json`, `hashlib`, `zipfile`, `pathlib`, `unittest`), PowerShell launchers, JSON Schema Draft 2020-12.

**Spec:** `docs/superpowers/specs/2026-09-28-grammar-card-json-schema-design.md`

## Global Constraints

- Schema version is exactly `1.0`.
- One input document produces one JSON document containing a `cards` array.
- Every card contains fixed `id`, `content`, `source`, and `review` objects; missing text uses `null`, missing lists use `[]`.
- A card groups equivalent forms in `variants` and distinct meanings in `usages`.
- Every usage has `meaning`, `connection`, `collocations`, `example.ja`, `example.zh`, and `notes`.
- AI must not invent meanings, examples, connections, notes, variants, or collocations.
- Scanned sources store the printed book page only and require one of `N1`, `N2`, `N3`, `N4`, `N5`.
- Conjugation tables, summary tables, headers, footers, watermarks, exercises, later examples, provenance years, and Base64 images do not enter final cards.
- Source documents, generated outputs, model caches, and secrets remain ignored by Git.
- Tests use synthetic fixtures and must not commit copyrighted source passages.
- This plan does not install or configure Dify; Dify integration receives its own plan after this foundation passes.

## Review Focus

- A card with two usages must remain one card and preserve fixed fields in both usage objects; Task 1 adds a schema fixture and assertion.
- A scanned card with a missing/invalid level or missing printed page must fail validation; Task 1 tests `N0`, `N6`, and `null` page cases.
- Equivalent grammar spellings must produce one stable ID regardless of array order while different sources remain distinct; Task 2 tests both cases.
- XMind nodes that resemble conjugation tables must be ignored without removing an adjacent grammar branch; Task 4 tests a synthetic mixed tree.
- MinerU Markdown containing a Base64 image and multiple examples must emit a clean envelope without the image payload while preserving source text for the language model; Task 3 tests both patterns.

---

## File Structure

- `pyproject.toml` — package metadata and the pinned runtime/test dependency.
- `schemas/grammar-card-v1.schema.json` — canonical machine-readable JSON 1.0 contract.
- `src/omedetou_cards/schema.py` — schema loading and strict validation.
- `src/omedetou_cards/ids.py` — deterministic card ID generation.
- `src/omedetou_cards/source.py` — source metadata construction and rules.
- `src/omedetou_cards/envelope.py` — common extraction-envelope types and serialization.
- `src/omedetou_cards/mineru_markdown.py` — MinerU Markdown cleanup and envelope conversion.
- `src/omedetou_cards/xmind.py` — direct XMind tree reading and envelope conversion.
- `src/omedetou_cards/cli.py` — local `validate`, `prepare-mineru`, and `prepare-xmind` commands.
- `scripts/cards/cards.ps1` — beginner-friendly PowerShell entry point using the project virtual environment.
- `prompts/grammar-card-extraction-v1.md` — exact Dify/LLM extraction contract; no API call yet.
- `tests/cards/` — synthetic fixtures and Python `unittest` coverage.

### Task 1: Canonical JSON Schema and validator

**Files:**
- Create: `pyproject.toml`
- Create: `schemas/grammar-card-v1.schema.json`
- Create: `src/omedetou_cards/__init__.py`
- Create: `src/omedetou_cards/schema.py`
- Create: `tests/cards/test_schema.py`
- Create: `tests/cards/fixtures/valid-multi-usage.json`
- Create: `tests/cards/fixtures/invalid-scanned-level.json`
- Create: `tests/cards/fixtures/invalid-scanned-page.json`

**Interfaces:**
- Consumes: the exact field names and enums from the JSON 1.0 spec.
- Produces: `load_schema() -> dict` and `validate_document(data: dict) -> None`; invalid input raises `jsonschema.ValidationError`.

- [ ] **Step 1: Write failing schema tests**

Add `GrammarCardSchemaTests` covering a valid two-usage card, a missing fixed optional field, `level` values `N0` and `N6`, a scanned source with `page: null`, a non-array `collocations`, and `needs_review` with an empty `issues` list.

- [ ] **Step 2: Run the tests and verify failure**

Run: `.\.venv\Scripts\python.exe -m unittest tests.cards.test_schema -v`  
Expected: FAIL because the package and schema do not exist.

- [ ] **Step 3: Add package metadata and JSON Schema**

Set `requires-python = ">=3.12,<3.13"` and dependency `jsonschema>=4,<5`. Define Draft 2020-12 objects with `additionalProperties: false`, fixed required keys, conditional scanned-source requirements, enum constraints, and the rule that `needs_review` requires at least one issue.

- [ ] **Step 4: Implement schema loading and validation**

Implement `load_schema() -> dict` and `validate_document(data: dict) -> None` in `schema.py`; resolve the schema path from the repository/package location without depending on the current working directory.

- [ ] **Step 5: Install the package and run the tests**

Run: `.\.venv\Scripts\python.exe -m pip install -e .`  
Run: `.\.venv\Scripts\python.exe -m unittest tests.cards.test_schema -v`  
Expected: all schema tests PASS.

- [ ] **Step 6: Commit**

```powershell
git add pyproject.toml schemas src/omedetou_cards/__init__.py src/omedetou_cards/schema.py tests/cards
git commit -m "feat: define grammar card JSON schema"
```

### Task 2: Stable IDs and source metadata

**Files:**
- Create: `src/omedetou_cards/ids.py`
- Create: `src/omedetou_cards/source.py`
- Create: `tests/cards/test_ids.py`
- Create: `tests/cards/test_source.py`

**Interfaces:**
- Consumes: `document_type`, document title, volume, lesson, printed page, grammar, and variants.
- Produces: `build_card_id(source: dict, grammar: str, variants: list[str]) -> str` and `build_source(document_type: str, document_title: str, *, level: str | None, volume: str | None, lesson: str | None, page: int | None) -> dict`.

- [ ] **Step 1: Write failing ID tests**

Test the `card_` prefix, 12 lowercase hexadecimal characters, repeatability, variant-order independence, Unicode normalization, and different IDs for the same grammar from different sources.

- [ ] **Step 2: Write failing source tests**

Test ordinary display `第三册12课重点语法`, XMind display `综合1 第三课`, scanned display `N1语法第6页`, and rejection of missing printed page or a level outside `N1` through `N5`.

- [ ] **Step 3: Run the tests and verify failure**

Run: `.\.venv\Scripts\python.exe -m unittest tests.cards.test_ids tests.cards.test_source -v`  
Expected: FAIL because both modules are missing.

- [ ] **Step 4: Implement deterministic IDs**

Implement `build_card_id(...)` using NFC Unicode normalization, whitespace normalization, sorted unique variants, canonical JSON with stable keys, and SHA-256 truncated to 12 lowercase hexadecimal characters.

- [ ] **Step 5: Implement source construction**

Implement `build_source(...)`; enforce scanned level/page rules and return every fixed source key with `null` equivalents represented as Python `None`.

- [ ] **Step 6: Run the tests and verify pass**

Run: `.\.venv\Scripts\python.exe -m unittest tests.cards.test_ids tests.cards.test_source -v`  
Expected: all tests PASS.

- [ ] **Step 7: Commit**

```powershell
git add src/omedetou_cards/ids.py src/omedetou_cards/source.py tests/cards/test_ids.py tests/cards/test_source.py
git commit -m "feat: add stable card identity and sources"
```

### Task 3: Common extraction envelope and MinerU Markdown adapter

**Files:**
- Create: `src/omedetou_cards/envelope.py`
- Create: `src/omedetou_cards/mineru_markdown.py`
- Create: `tests/cards/test_mineru_markdown.py`
- Create: `tests/cards/fixtures/mineru-synthetic.md`

**Interfaces:**
- Consumes: MinerU Markdown plus document metadata supplied by the caller.
- Produces: `ExtractionEnvelope` with `schema_version`, `document`, `extraction_method`, and ordered `blocks`; `prepare_mineru_markdown(markdown: str, document: dict, extraction_method: str) -> ExtractionEnvelope`.

- [ ] **Step 1: Write the failing adapter tests**

Use a synthetic Markdown fixture containing headings, a Base64 image, a conjugation table, two examples, a watermark marker, and adjacent grammar sections. Assert the envelope contains no Base64 payload or table block, keeps section order, and retains both examples in the intermediate text so the later prompt can choose the first per usage.

- [ ] **Step 2: Run the test and verify failure**

Run: `.\.venv\Scripts\python.exe -m unittest tests.cards.test_mineru_markdown -v`  
Expected: FAIL because the modules are missing.

- [ ] **Step 3: Implement the extraction envelope**

Define `ExtractionEnvelope` and `ExtractionBlock` dataclasses with `to_dict()` methods. The envelope is an intermediate contract only and must not reuse the final card schema version as its format identifier.

- [ ] **Step 4: Implement Markdown cleanup and segmentation**

Implement `prepare_mineru_markdown(...)`; strip data-image lines and detected Markdown tables, preserve headings and prose order, and mark ambiguous table-adjacent text with an envelope warning instead of silently dropping it.

- [ ] **Step 5: Run the test and verify pass**

Run: `.\.venv\Scripts\python.exe -m unittest tests.cards.test_mineru_markdown -v`  
Expected: PASS.

- [ ] **Step 6: Commit**

```powershell
git add src/omedetou_cards/envelope.py src/omedetou_cards/mineru_markdown.py tests/cards/test_mineru_markdown.py tests/cards/fixtures/mineru-synthetic.md
git commit -m "feat: prepare MinerU text for card extraction"
```

### Task 4: Direct XMind adapter

**Files:**
- Create: `src/omedetou_cards/xmind.py`
- Create: `tests/cards/test_xmind.py`
- Create: `tests/cards/fixtures/xmind-synthetic/content.json`
- Create: `tests/cards/fixtures/xmind-synthetic.xmind` during the test only

**Interfaces:**
- Consumes: an `.xmind` ZIP containing `content.json`.
- Produces: `prepare_xmind(path: Path) -> ExtractionEnvelope`, preserving ordered node paths such as `综合1 / 第三课 / ～しか～ない`.

- [ ] **Step 1: Write the failing XMind tests**

Build the synthetic `.xmind` archive in the test temporary directory. Assert course/lesson/grammar hierarchy and sibling order are preserved, explanatory child nodes remain attached to their grammar node, and a branch titled `动词变形总结` with table-like descendants is ignored without removing the next grammar branch.

- [ ] **Step 2: Run the test and verify failure**

Run: `.\.venv\Scripts\python.exe -m unittest tests.cards.test_xmind -v`  
Expected: FAIL because `prepare_xmind` does not exist.

- [ ] **Step 3: Implement direct XMind parsing**

Implement ZIP and `content.json` validation, ordered depth-first traversal, course/lesson path capture, and conservative conjugation-table filtering. Unrecognized structures must add warnings instead of being silently discarded.

- [ ] **Step 4: Run the test and verify pass**

Run: `.\.venv\Scripts\python.exe -m unittest tests.cards.test_xmind -v`  
Expected: PASS.

- [ ] **Step 5: Run read-only smoke checks on the two real XMind files**

Run the adapter against `D:\02日语\综合1知识点.xmind` and `D:\02日语\综合2知识点.xmind`, writing envelopes only under ignored `output/cards/intermediate/`.  
Expected: both outputs are non-empty, preserve lesson paths, and do not stage source content.

- [ ] **Step 6: Commit**

```powershell
git add src/omedetou_cards/xmind.py tests/cards/test_xmind.py tests/cards/fixtures/xmind-synthetic/content.json
git commit -m "feat: add direct XMind source adapter"
```

### Task 5: Extraction prompt contract

**Files:**
- Create: `prompts/grammar-card-extraction-v1.md`
- Create: `tests/cards/test_prompt_contract.py`

**Interfaces:**
- Consumes: one extraction envelope serialized as JSON.
- Produces: a prompt whose model response is exactly one final JSON 1.0 document; response validation uses Task 1 `validate_document`.

- [ ] **Step 1: Write the failing prompt contract test**

Assert the prompt names every fixed field and enum, instructs one grammar per card, groups variants/usages, selects only the first example per usage, forbids invention, ignores conjugation tables, and requires printed page plus `N1`–`N5` for scanned sources.

- [ ] **Step 2: Run the test and verify failure**

Run: `.\.venv\Scripts\python.exe -m unittest tests.cards.test_prompt_contract -v`  
Expected: FAIL because the prompt is missing.

- [ ] **Step 3: Write the versioned prompt**

Write Chinese extraction instructions with a single JSON-only response requirement. Include separate ordinary PDF, scanned PDF, and XMind source rules and require `needs_review` rather than guessing.

- [ ] **Step 4: Run the test and verify pass**

Run: `.\.venv\Scripts\python.exe -m unittest tests.cards.test_prompt_contract -v`  
Expected: PASS.

- [ ] **Step 5: Commit**

```powershell
git add prompts/grammar-card-extraction-v1.md tests/cards/test_prompt_contract.py
git commit -m "docs: define card extraction prompt contract"
```

### Task 6: Beginner-friendly local CLI and end-to-end dry run

**Files:**
- Create: `src/omedetou_cards/cli.py`
- Create: `scripts/cards/cards.ps1`
- Create: `tests/cards/test_cli.py`
- Modify: `README.md`

**Interfaces:**
- Consumes: final card JSON, MinerU Markdown, or XMind path.
- Produces: commands `validate <json>`, `prepare-mineru <markdown> --type <ordinary_pdf|scanned_pdf>`, and `prepare-xmind <xmind>`; all generated files go under ignored `output/cards/`.

- [ ] **Step 1: Write failing CLI tests**

Test successful validation, nonzero exit with readable JSON-path error for invalid input, MinerU envelope creation, XMind envelope creation, Unicode paths, and refusal to overwrite an existing output unless `--force` is supplied.

- [ ] **Step 2: Run the tests and verify failure**

Run: `.\.venv\Scripts\python.exe -m unittest tests.cards.test_cli -v`  
Expected: FAIL because the CLI is missing.

- [ ] **Step 3: Implement the Python CLI**

Implement `main(argv: list[str] | None = None) -> int` with `argparse`; errors go to stderr, success prints the exact output path, and no command invokes an external language model.

- [ ] **Step 4: Add the PowerShell launcher**

Implement `scripts/cards/cards.ps1` to locate `.venv\Scripts\python.exe`, preserve Unicode arguments, and invoke `python -m omedetou_cards.cli`.

- [ ] **Step 5: Document the local workflow**

Add README commands for preparing MinerU/XMind envelopes and validating a final JSON file. Clearly label Dify/model extraction as the next milestone.

- [ ] **Step 6: Run unit and repository tests**

Run: `.\.venv\Scripts\python.exe -m unittest discover -s tests/cards -v`  
Run: `Get-ChildItem tests -Filter *.ps1 | ForEach-Object { & $_.FullName; if (-not $?) { throw "Failed: $($_.Name)" } }`  
Expected: all card tests and all existing MinerU tests PASS.

- [ ] **Step 7: Run representative dry runs**

Prepare an envelope from an existing ignored MinerU Markdown result and from each real XMind file. Validate the committed valid fixture as a final-card example.  
Expected: outputs exist only under `output/cards/`, XMind lesson paths are present, and `git status --short` contains no source documents or generated outputs.

- [ ] **Step 8: Commit**

```powershell
git add src/omedetou_cards/cli.py scripts/cards/cards.ps1 tests/cards/test_cli.py README.md
git commit -m "feat: add local grammar card data tools"
```

### Task 7: Milestone verification and Dify handoff

**Files:**
- Create: `docs/grammar-card-json-validation.md`

**Interfaces:**
- Consumes: Tasks 1–6 and representative local dry-run evidence.
- Produces: a foundation `PASS` or `FAIL` decision and the exact interfaces the later Dify plan must consume.

- [ ] **Step 1: Run the complete verification suite**

Run all Python card tests, PowerShell MinerU tests, `git diff --check`, and ignore checks for `.venv`, `runtime`, `data`, `output`, and source documents.  
Expected: all tests PASS and runtime/source data remain ignored.

- [ ] **Step 2: Review the real-source envelopes**

Record counts, preserved course/lesson paths, ignored table branches, warnings, and file sizes without copying copyrighted passages into Git.

- [ ] **Step 3: Write the validation and handoff report**

Document the Schema path, prompt path, CLI commands, intermediate envelope fields, validation command, known limitations, and the required Dify inputs/outputs.

- [ ] **Step 4: Commit**

```powershell
git add docs/grammar-card-json-validation.md
git commit -m "docs: record grammar card foundation gate"
```

- [ ] **Step 5: Stop for user review**

Do not install Dify or configure DeepSeek until the user reviews the JSON foundation outputs and approves the next milestone.
