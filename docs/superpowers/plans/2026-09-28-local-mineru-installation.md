# Local MinerU Installation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Install a reproducible local MinerU 4 environment on the D drive, expose its loopback-only API, and evaluate one ordinary PDF, one scanned PDF, and one XMind-exported PDF.

**Architecture:** MinerU runs in a project-local Python 3.12 virtual environment on Windows with `MINERU_HOME` and all generated data under `D:\02日语\おめでどう`. The first pass uses the CPU-capable `basic` tier and exposes only `127.0.0.1:8000`; Dify and Docker are a later milestone after parsing quality is reviewed.

**Tech Stack:** Windows 11, Python 3.12, MinerU 4.x, PowerShell, Git

**Spec:** `docs/superpowers/specs/2026-09-28-japanese-grammar-card-platform-design.md`

## Global Constraints

- Install MinerU `>=4.0,<5` in `.venv`; do not fork or modify upstream MinerU.
- Keep runtime state, caches, model files, parsed output, logs, secrets, and copyrighted source documents out of Git.
- Bind the MinerU API to `127.0.0.1:8000`; do not expose it publicly.
- Use the CPU-capable `basic` tier for the first acceptance run.
- Store project-controlled files under `D:\02日语\おめでどう`.
- Do not install Dify until the MinerU validation report is reviewed.

## File map

- `.gitignore`: excludes virtual environments, runtime state, model caches, logs, parsed artifacts, and secrets.
- `README.md`: records the project purpose and the verified local MinerU commands.
- `infra/mineru/env.example`: documents stable local paths and API settings without secrets.
- `scripts/mineru/preflight.ps1`: validates Windows version, Python version, free disk, and port availability.
- `scripts/mineru/install.ps1`: creates `.venv`, installs the pinned MinerU range, and reports the installed version.
- `scripts/mineru/start-api.ps1`: starts the loopback-only MinerU V1 API with project-local state.
- `scripts/mineru/check-api.ps1`: verifies the V1 health and capability endpoints.
- `scripts/mineru/parse-file.ps1`: parses one external source file into the ignored evaluation directory.
- `docs/mineru-validation.md`: records the three representative inputs, commands, timings, and quality findings.

## Review Focus

- A source path containing Japanese characters and spaces must reach MinerU without quoting corruption; Task 3 verifies the ordinary sample path.
- A scanned PDF whose native extraction is empty must produce OCR-backed content or an explicit failure; Task 3 verifies the scanned sample.
- An XMind PDF may preserve text while losing graph hierarchy; Task 3 records hierarchy accuracy separately from OCR accuracy.
- Port 8000 already in use must stop startup with a clear message; Task 2 verifies this before launching the API.
- A failed or interrupted model download must be safely rerunnable without committing partial cache files; Task 1 verifies cache location and Task 2 reruns installation/version checks.

---

### Task 1: Project safeguards and environment preflight

**Files:**
- Create: `.gitignore`
- Create: `README.md`
- Create: `infra/mineru/env.example`
- Create: `scripts/mineru/preflight.ps1`

**Interfaces:**
- Consumes: Windows host information and project root derived from the script location.
- Produces: a zero exit code only when Python 3.12, at least 25 GB free on D, and port 8000 availability are confirmed; stable environment names `MINERU_HOME`, `MINERU_OUTPUT_DIR`, `MINERU_API_HOST`, and `MINERU_API_PORT`.

- [ ] **Step 1: Add repository exclusions**

Exclude `.venv/`, `data/`, `output/`, `logs/`, `.env`, model caches, Python caches, and generated MinerU artifacts while retaining `.gitkeep` files when needed.

- [ ] **Step 2: Add the preflight script**

Implement `scripts/mineru/preflight.ps1` with parameters `ProjectRoot` and `RequiredFreeGB = 25`. It must print Python discovery, D-drive free space, and port 8000 status, then return non-zero for an incompatible Python version, insufficient disk, or occupied port.

- [ ] **Step 3: Run preflight and confirm the expected prerequisite failure**

Run: `powershell -ExecutionPolicy Bypass -File scripts/mineru/preflight.ps1`

Expected before Python installation: non-zero exit with a clear `Python 3.12 not found` message; disk and port checks still report their values.

- [ ] **Step 4: Install Python 3.12 if absent**

Use the official Python distribution through Windows Package Manager. Do not install into the project directory or replace unrelated Python installations.

- [ ] **Step 5: Re-run preflight**

Run: `powershell -ExecutionPolicy Bypass -File scripts/mineru/preflight.ps1`

Expected: exit code 0, Python `3.12.x`, at least 25 GB free on D, and `127.0.0.1:8000` available.

- [ ] **Step 6: Document the verified prerequisite commands and commit**

Update `README.md`, then commit `.gitignore`, `README.md`, `infra/mineru/env.example`, and `scripts/mineru/preflight.ps1` with message `chore: add MinerU environment preflight`.

### Task 2: Reproducible MinerU installation and local API

**Files:**
- Create: `scripts/mineru/install.ps1`
- Create: `scripts/mineru/start-api.ps1`
- Create: `scripts/mineru/check-api.ps1`
- Modify: `README.md`

**Interfaces:**
- Consumes: Task 1 environment names and a Python 3.12 launcher.
- Produces: `.venv\Scripts\mineru.exe`, `.venv\Scripts\mineru-kit.exe`, and a V1 parsing API at `http://127.0.0.1:8000` using project-local `MINERU_HOME`.

- [ ] **Step 1: Add the idempotent installation script**

Implement `scripts/mineru/install.ps1` to create `.venv` with Python 3.12, upgrade pip, install `mineru>=4.0,<5`, set `MINERU_HOME` under `data/mineru-home`, and print the installed MinerU version. A second run must reuse the environment and succeed.

- [ ] **Step 2: Execute installation**

Run: `powershell -ExecutionPolicy Bypass -File scripts/mineru/install.ps1`

Expected: MinerU 4.x is installed and both CLI entry points exist. Network download approval may be required.

- [ ] **Step 3: Verify the installation is rerunnable**

Run the installation script a second time.

Expected: exit code 0 with the same compatible MinerU version and no duplicate environment.

- [ ] **Step 4: Add API start and health scripts**

Implement `start-api.ps1` to reject an occupied port, set project-local state paths, and run `mineru-kit api-server --host 127.0.0.1 --port 8000 --tier basic`. Implement `check-api.ps1` to call `/v1/health` and fail unless the response is healthy.

- [ ] **Step 5: Start and verify the API**

Run the API in a persistent terminal, then run `powershell -ExecutionPolicy Bypass -File scripts/mineru/check-api.ps1`.

Expected: health check succeeds and the API documentation is reachable at `http://127.0.0.1:8000/docs`.

- [ ] **Step 6: Verify occupied-port handling**

While the API is running, invoke `start-api.ps1` again.

Expected: non-zero exit with a message that port 8000 is already in use; the existing API remains healthy.

- [ ] **Step 7: Document operation and commit**

Update `README.md` with install, start, health, stop, cache location, and recovery instructions. Commit with message `feat: add local MinerU API runtime`.

### Task 3: Three-source parsing evaluation

**Files:**
- Create: `scripts/mineru/parse-file.ps1`
- Create: `docs/mineru-validation.md`
- Modify: `README.md`

**Interfaces:**
- Consumes: a `-SourcePath` outside the repository, a `-SourceType` value of `ordinary_pdf`, `scanned_pdf`, or `mind_map_pdf`, and the Task 2 MinerU environment.
- Produces: ignored output under `output/mineru/<source-type>/<safe-file-stem>/` and a committed qualitative report containing no copyrighted full text.

- [ ] **Step 1: Add the parse wrapper**

Implement `parse-file.ps1` with mandatory `SourcePath` and `SourceType` parameters. Validate extension and existence, preserve Unicode paths, create a collision-safe output directory, set `MINERU_HOME`, and invoke `mineru-kit parse` for the complete document at tier `basic`.

- [ ] **Step 2: Verify ordinary PDF parsing**

Run against `D:\02日语\综合1\第四课\文本\第一册04课重点语法.pdf`.

Expected: non-empty structured output, Japanese and Chinese text remain readable, and the first five grammar units preserve reading order.

- [ ] **Step 3: Verify scanned PDF parsing**

Run against `D:\02日语\复习资料\【新日本语能力考试N1-N5文法详解 冲鸭教育最新汇编版】.pdf`.

Expected: OCR-backed non-empty output; record recognition errors, watermark interference, page identity, and processing time for five grammar points.

- [ ] **Step 4: Identify and verify the XMind-exported PDF**

Ask the user for the exact local path if it cannot be uniquely identified from the existing files, then run the wrapper with `mind_map_pdf`.

Expected: record text accuracy and separately score whether colors, connectors, and parent-child relationships survive. Do not mark hierarchy as passed merely because all text is present.

- [ ] **Step 5: Complete the validation report**

In `docs/mineru-validation.md`, record MinerU version, runtime tier, hardware, source metadata, five-unit manual checks per type, timings, failures, and the decision for each source branch. Include excerpts only when short enough for diagnosis; do not reproduce the source documents.

- [ ] **Step 6: Run repository safety checks**

Run: `git status --short` and `git check-ignore -v .venv data output logs`

Expected: no virtual environment, models, generated output, secrets, or source PDFs are staged or unignored.

- [ ] **Step 7: Commit the evaluation tooling and report**

Commit only scripts, documentation, and safe metadata with message `test: evaluate MinerU parsing sources`.

### Task 4: MinerU milestone review

**Files:**
- Modify: `docs/mineru-validation.md`

**Interfaces:**
- Consumes: Task 3 evidence.
- Produces: a recorded `PASS`, `PASS_WITH_XMIND_VISION_FALLBACK`, or `FAIL` decision that gates local Dify installation.

- [ ] **Step 1: Review the three acceptance results**

Ordinary and scanned PDFs must be usable for downstream grammar extraction. XMind limitations must be characterized and assigned either MinerU-only handling or a later vision-model fallback.

- [ ] **Step 2: Record the gate decision**

Add the decision and rationale to `docs/mineru-validation.md`; a `FAIL` decision must name the failed source type and the next parser experiment.

- [ ] **Step 3: Verify clean repository state and commit**

Run `git diff --check`, review `git status --short`, and commit the final gate update with message `docs: record MinerU validation decision`.

- [ ] **Step 4: Stop for user review**

Present the report and parsed samples locally. Do not install Dify until the user reviews the MinerU outcome.
