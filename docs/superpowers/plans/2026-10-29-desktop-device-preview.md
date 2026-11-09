# Desktop Device Preview Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a desktop-only device preview page that renders the real learner App at selectable iPhone sizes and update the one-click launcher to open it.

**Architecture:** A standalone `device-preview.html` hosts the existing `/frontend/` entry in an iframe. A small ES module owns device presets, persisted selection, and scale calculation; the production App remains unchanged. The existing dev server explicitly allows the new preview assets, and the desktop launcher opens the preview URL.

**Tech Stack:** Vanilla HTML/CSS/JavaScript, Node.js built-in test runner, existing PowerShell launcher.

**Spec:** `docs/superpowers/specs/2026-10-29-desktop-device-preview-design.md`

## Global Constraints

- The selector is desktop-development-only and must never render inside the learner App.
- Presets are Adaptive, iPhone SE `375 × 667`, iPhone 13/14 `390 × 844`, and iPhone 14 Pro Max `430 × 932`.
- No landscape control.
- Fixed devices scale visually to fit without changing the iframe's logical viewport.
- The original learner URL remains `http://127.0.0.1:4173/frontend/`.
- The desktop launcher opens `http://127.0.0.1:4173/frontend/device-preview.html`.

## Review Focus

- Very short desktop viewport: fixed phone remains fully visible by scaling below `1`.
- Large desktop viewport: fixed phone never scales above `1` and becomes artificially enlarged.
- Unknown persisted device key: preview falls back to Adaptive.
- Resize after selecting a fixed device: scale is recalculated without reloading the App.
- Dev-server allowlist: preview HTML, JS, and CSS are served while unapproved paths remain rejected.

---

### Task 1: Device Preview Model

**Files:**
- Create: `frontend/lib/device-preview.js`
- Test: `frontend/tests/device-preview.test.js`

**Interfaces:**
- Produces: `DEVICE_PRESETS`, `resolveDevice(key)`, and `calculatePreviewScale({ viewportWidth, viewportHeight, deviceWidth, deviceHeight, chromeHeight, gutter })`.

- [ ] **Step 1: Write failing model tests**

Test exact preset sizes, unknown-key fallback, scale below one for constrained viewports, and scale capped at one for large viewports.

- [ ] **Step 2: Run the focused test and verify failure**

Run: `node --test frontend/tests/device-preview.test.js`
Expected: FAIL because `frontend/lib/device-preview.js` does not exist.

- [ ] **Step 3: Implement the minimal model**

Use immutable preset records. `calculatePreviewScale` returns `Math.min(1, availableWidth / deviceWidth, availableHeight / deviceHeight)` with non-negative available dimensions.

- [ ] **Step 4: Run the focused test and verify pass**

Run: `node --test frontend/tests/device-preview.test.js`
Expected: PASS.

### Task 2: Standalone Desktop Preview Page

**Files:**
- Create: `frontend/device-preview.html`
- Create: `frontend/device-preview.js`
- Create: `frontend/styles/device-preview.css`
- Modify: `frontend/dev-server.mjs`
- Modify: `frontend/tests/dev-server.test.js`
- Test: `frontend/tests/device-preview-page.test.js`

**Interfaces:**
- Consumes: Task 1 exports.
- Produces: `/frontend/device-preview.html`, which embeds `/frontend/` in iframe `#device-frame` and stores the selected key under `omedetou.previewDevice`.

- [ ] **Step 1: Write failing page and server contract tests**

Assert the page has one device selector, dimension label, iframe pointing to `./`, no landscape control, all required module/style references, and that the dev server serves all three new files.

- [ ] **Step 2: Run focused tests and verify failure**

Run: `node --test frontend/tests/device-preview-page.test.js frontend/tests/dev-server.test.js`
Expected: FAIL because preview assets are absent or rejected.

- [ ] **Step 3: Implement HTML, CSS, and controller**

Render a compact top toolbar and centered phone stage. Adaptive mode fills the available preview area up to the App's `430px` maximum; fixed mode sets exact iframe width/height and applies `transform: scale(...)` to its wrapper. Recalculate on selection and `resize`, persist only the preset key, and fall back through `resolveDevice`.

- [ ] **Step 4: Extend only the static allowlist**

Allow `device-preview.html`, `device-preview.js`, and `styles/device-preview.css` without weakening path traversal or API restrictions.

- [ ] **Step 5: Run focused tests and verify pass**

Run: `node --test frontend/tests/device-preview.test.js frontend/tests/device-preview-page.test.js frontend/tests/dev-server.test.js`
Expected: PASS.

### Task 3: One-Click Launcher Integration and Full Verification

**Files:**
- Modify: `scripts/start-omedetou.ps1`
- Create: `frontend/tests/desktop-launcher.test.js`
- Modify: `frontend/README.md`

**Interfaces:**
- Consumes: Task 2 preview URL.
- Produces: desktop launcher behavior that opens the admin page and device preview page while health-checking the original learner App URL.

- [ ] **Step 1: Write the failing launcher contract test**

Assert the PowerShell script keeps `http://127.0.0.1:4173/frontend/` as the readiness URL and opens `http://127.0.0.1:4173/frontend/device-preview.html`.

- [ ] **Step 2: Run the focused test and verify failure**

Run: `node --test frontend/tests/desktop-launcher.test.js`
Expected: FAIL because the launcher still opens the learner URL.

- [ ] **Step 3: Update launcher and README**

Add a separate `$frontendPreviewUrl` and open it only after both services are ready. Document desktop preview versus real-phone URLs and the available presets.

- [ ] **Step 4: Run frontend tests**

Run: `npm test`
Working directory: `frontend`
Expected: all tests pass with zero failures.

- [ ] **Step 5: Run live smoke checks**

Start the existing backend and frontend services, request `/frontend/device-preview.html`, its JS/CSS assets, and `/frontend/`; expect HTTP `200` for each. Confirm the desktop shortcut still points to `scripts/start-omedetou.ps1`.

