# Japanese Grammar Card Platform - Local Foundation Design

## Goal

Build a local-first tool that converts Japanese grammar source material into one structured card per grammar point. The first milestone proves document parsing quality before building the complete Dify workflow, backend, frontend, or public deployment.

The user is the initial operator and learner. Success means that ordinary PDFs, XMind-exported PDFs, and a scanned textbook can be processed predictably, with errors visible and source references preserved.

## Confirmed source types

1. Ordinary PDFs with selectable Japanese and Chinese text.
2. Two XMind-exported PDFs whose color blocks, connectors, and spatial hierarchy carry meaning.
3. One scanned textbook PDF containing Japanese and Chinese text, watermarks, and page-layout noise.

One grammar point becomes one card. During the first version, the operator manually chooses the source type during upload.

## Chosen approach

Use a split local environment suited to the current Windows hardware:

- MinerU runs in a project-local Python environment on Windows, initially using the CPU/basic tier.
- Docker Desktop and WSL2 provide the later Dify runtime.
- MinerU exposes document parsing through a local HTTP API, so Dify is independent of MinerU's process type.
- Dify Community Edition provides workflow orchestration after MinerU quality is validated.
- DeepSeek API provides the initial language model after the parsing milestone.
- A custom backend and frontend are deferred until the workflow is reliable.

The project will not fork MinerU or Dify. They remain independently versioned dependencies. This repository will contain the application's configuration, workflow exports, integration code, tests, and documentation. This keeps upstream upgrades manageable and makes the ownership and licensing boundaries clear.

## Repository and storage layout

Project root:

`D:\02日语\おめでどう`

Planned contents:

- `infra/`: local container configuration and environment templates.
- `workflows/`: exported Dify workflow files.
- `backend/`: later application API and integration code.
- `frontend/`: later learner-facing application.
- `tests/fixtures/`: small, legally shareable test samples or synthetic fixtures only.
- `docs/`: architecture, setup, operation, and migration documentation.
- `data/`: local runtime data, ignored by Git.

Large source PDFs, parsed artifacts, model weights, secrets, databases, and user uploads must not be committed to GitHub. Runtime data and model caches should be placed on the D drive where practical.

## Processing architecture

### Phase 1: MinerU validation

Run MinerU locally in a project-owned Python environment and test one representative file from each source type. Keep `MINERU_HOME`, model caches, and generated outputs under the project data area on the D drive. Do not use the current MinerU 4 NVIDIA Docker image for this milestone because the available RTX 2060 is below the practical memory target for the standard VLM container and the official non-NVIDIA Docker path is not yet current.

- Ordinary PDF: use native/standard document parsing and verify reading order.
- Scanned textbook: use OCR and verify mixed Japanese/Chinese recognition, watermark tolerance, headings, examples, and page identity.
- XMind PDF: evaluate both structured parsing and page-image output. Plain extracted text is not sufficient because connectors, positions, and colors encode relationships.

The validation output is Markdown/structured content plus diagnostic artifacts. No card-generation workflow is accepted until the source content is readable and correctly ordered.

### Phase 2: Local Dify integration

Install Dify Community Edition locally after MinerU passes the validation gate. Dify calls MinerU over the local container network or a host-accessible local API.

The initial workflow is:

1. Upload a file.
2. Select `ordinary_pdf`, `mind_map_pdf`, or `scanned_pdf`.
3. Route to the matching parsing branch.
4. Normalize the parsed result into a common intermediate document format.
5. Ask DeepSeek to identify grammar-point boundaries and produce card objects.
6. Validate the result against a fixed JSON schema.
7. Return valid cards plus warnings and source references.

The XMind branch may use a vision-capable model in addition to MinerU. This is decided by the Phase 1 evidence rather than assumed in advance.

### Phase 3: Application and deployment

After the workflow is stable, add a backend and frontend. The frontend never stores or calls provider secrets directly. The backend authenticates users, accepts uploads, calls the Dify API, stores cards, and returns safe results.

For public deployment, move the containerized services and persistent data to cloud infrastructure. A single adequately sized server is acceptable for the first private release. MinerU can later be separated from Dify and the database if resource use grows.

## Card and provenance requirements

The exact JSON schema will be designed after parsing validation. At minimum, each card must be traceable to:

- source file identifier;
- source page or page range when available;
- source type;
- extraction warnings;
- the original excerpt used to create the card.

The model must not silently invent missing explanations or examples. Uncertain fields should be marked for review.

## Security and privacy

- Keep all API keys in local environment files excluded from Git.
- Do not expose the local MinerU or Dify service to the public internet during development.
- Do not commit copyrighted textbooks or extracted full-text results to the public repository.
- Replace default service secrets before any public deployment.
- Add authentication, file-size limits, file-type validation, and rate limits before accepting public uploads.

## Open-source boundaries

The application repository will have its own license selected before public release. It will document that it integrates MinerU and Dify and will retain required attribution. Upstream source code will not be copied into this repository unless a specific patch is required and its license obligations are reviewed.

The public repository should contain reproducible setup instructions and pinned compatible versions, but not third-party model files, proprietary documents, credentials, or runtime databases.

## Failure handling

- A parser failure returns a clear status, source filename, and diagnostic message.
- Near-empty extraction triggers the OCR branch or a review warning.
- Invalid model JSON is repaired or retried once, then returned as a validation failure rather than silently accepted.
- Each page or document unit records enough provenance to re-run only the failed item.
- Large documents are processed in bounded page batches when required.

## Verification gates

### Environment gate

- The project-local Python environment and MinerU start successfully.
- Persistent data resides on the intended drive.
- Services are reachable locally and not publicly exposed.
- WSL2 and Docker are verified later, before the Dify phase begins.

### MinerU gate

For each of the three representative source types, manually compare at least five grammar points or equivalent content units. Record:

- missing or corrupted Japanese text;
- incorrect Chinese text;
- reading-order errors;
- lost hierarchy or wrong parent-child relationships;
- incorrect page references.

MinerU passes when ordinary and scanned PDFs are usable for downstream extraction and the XMind limitation is explicitly characterized.

### Dify gate

- Dify can call the local MinerU service.
- DeepSeek credentials remain server-side.
- The workflow returns schema-valid card JSON.
- Invalid or uncertain cards are surfaced for review.

## Initial implementation scope

The first implementation plan covers only:

1. A project-local Python runtime and MinerU installation.
2. Local MinerU API deployment under this project's operational control.
3. Persistent storage configuration on the D drive.
4. Three-source parsing evaluation and a short results report.

Installing Dify begins only after the MinerU validation gate is reviewed.

## Deferred work

- Final card JSON schema.
- Dify workflow implementation.
- DeepSeek and Gemini provider configuration.
- User accounts and card database.
- Frontend and backend application code.
- Cloud hosting, domains, HTTPS, monitoring, and backups.
- Fully automatic source-type detection.
