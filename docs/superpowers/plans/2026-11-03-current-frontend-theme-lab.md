# Current Frontend Theme Lab Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Upgrade the local theme lab so it recolors the five current real learning routes inside a same-origin phone preview.

**Architecture:** Keep the lab as a standalone development page. Embed the real App in a same-origin iframe, navigate it by hash, and inject temporary semantic token overrides into the iframe document root. Put pure theme state and route mapping in a focused module so behavior can be tested without a browser.

**Tech Stack:** HTML, CSS, browser JavaScript modules, Node test runner.

**Spec:** `docs/superpowers/specs/2026-11-03-current-frontend-theme-lab-design.md`

## Global Constraints

- Cover only learning home, cards, meaning practice, connection practice, and comprehensive practice.
- Never write SQLite, call a theme persistence API, or modify `styles/tokens.css` from the lab.
- Keep the tool out of formal App navigation and require the existing local service/login state.
- Preserve the development server allowlist model.

## Review Focus

- Iframe navigation must use only the five approved same-origin hashes.
- Token application must wait for and survive each iframe page load.
- Reset must restore every token to its initial value.
- Copy output must match the values actually applied to the preview.
- A blocked or unloaded iframe must show a useful status instead of throwing.

---

### Task 1: Testable theme-lab model

**Files:**
- Create: `frontend/lib/theme-lab.js`
- Modify: `frontend/tests/theme-lab.test.js`

**Interfaces:**
- Produces: `THEME_ROUTES`, `normalizeThemeValues(values, allowedTokens)`, `formatThemeParameters(values)`, and `applyThemeValues(style, values)`.

- [ ] Add failing tests for the five exact route hashes, allowed-token filtering, CSS application, and formatted output.
- [ ] Run `node --test tests/theme-lab.test.js` and confirm failure because the module is absent.
- [ ] Implement the smallest pure module satisfying the tests.
- [ ] Re-run the focused test and confirm it passes.

### Task 2: Real App lab interface

**Files:**
- Modify: `frontend/theme-lab.html`
- Modify: `frontend/theme-lab.js`
- Modify: `frontend/styles/theme-lab.css`
- Modify: `frontend/tests/theme-lab.test.js`

**Interfaces:**
- Consumes: Task 1 exports.
- Produces: same-origin iframe preview, five route controls, grouped token controls, reset/copy actions, and load/error status.

- [ ] Add failing page-contract tests for the iframe, five routes, grouped token inputs, copy/reset controls, and status surface.
- [ ] Run the focused test and confirm the old static page fails those assertions.
- [ ] Replace the static preview with the real App iframe and wire temporary CSS overrides on every iframe load.
- [ ] Add desktop-first responsive styling with a phone-shaped preview and no landscape control.
- [ ] Re-run the focused test and confirm it passes.

### Task 3: Local server exposure and documentation

**Files:**
- Modify: `frontend/dev-server.mjs`
- Modify: `frontend/tests/dev-server.test.js`
- Modify: `frontend/README.md`

**Interfaces:**
- Consumes: the theme lab HTML/JS/CSS from Task 2.
- Produces: `http://127.0.0.1:4173/frontend/theme-lab.html` while preserving rejection of non-allowlisted files.

- [ ] Add a failing server test proving all theme-lab assets are served and unrelated files remain rejected.
- [ ] Run the focused server test and confirm the theme lab is rejected before the allowlist change.
- [ ] Add only the theme-lab assets to the allowlist and document the URL and temporary behavior.
- [ ] Run focused tests, then `node --test tests/*.test.js`.
- [ ] Open the tool against the running local App and manually verify route switching, live color changes, reset, and absence of console errors.
