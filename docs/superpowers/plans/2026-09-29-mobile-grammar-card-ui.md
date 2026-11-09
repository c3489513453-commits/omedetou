# Mobile Grammar Card UI Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [x]`) syntax for tracking.

**Goal:** Build a high-fidelity, mobile-first grammar-card page for おめでどう that renders JSON 1.0 mock data and can be previewed through a local browser link.

**Architecture:** Add a dependency-free static frontend under `frontend/`, split into JSON-compatible mock data, pure view-model/render helpers, page interaction, and theme/layout styling. The UI consumes only normalized card objects, so a future API can replace the mock-data import without changing card rendering.

**Tech Stack:** Semantic HTML5, CSS custom properties, ES modules, Pointer Events, Node.js built-in test runner, local HarmonyOS Sans font files

**Spec:** `docs/superpowers/specs/2026-09-29-mobile-grammar-card-ui-design.md`

## Global Constraints

- Do not modify the JSON 1.0 schema, MinerU pipeline, Dify configuration, or Python card tooling.
- Use only the existing JSON 1.0 field names and meanings.
- Keep data, rendering, interaction, and visual tokens in separate files.
- Use HarmonyOS Sans Light only for the lowest-level annotations such as progress copy, source text, and swipe hints.
- Hide an optional content region when its value is `null`, an empty string, or an empty array.
- Keep every usage of one grammar item inside the same card.
- Optimize first for 375–430px iPhone-width viewports and do not clip long learning content.
- Keep colors, typography, radii, spacing, and shadows configurable through CSS custom properties.
- The first version is local-only and must not add accounts, uploads, persistence, analytics, or backend calls.

## Review Focus

- A usage with both example values missing renders no empty example container; test in Task 2.
- A card with several usages keeps every usage in one card and labels sections consistently; test in Task 2.
- Empty variants, connection, collocations, and notes leave no orphan labels; test in Task 2.
- A `needs_review` card shows a quiet review notice while a `ready` card does not; test in Task 2.
- Swipe and button navigation clamp or wrap consistently and ignore short accidental drags; test in Task 3.

---

### Task 1: Static Frontend Foundation and Data Adapter

**Files:**
- Create: `frontend/index.html`
- Create: `frontend/package.json`
- Create: `frontend/data/grammar-cards.js`
- Create: `frontend/lib/card-model.js`
- Create: `frontend/tests/card-model.test.js`
- Create: `frontend/assets/fonts/HarmonyOS_Sans_Light.ttf`
- Create: `frontend/assets/fonts/HarmonyOS_Sans_Regular.ttf`
- Create: `frontend/assets/fonts/HarmonyOS_Sans_Medium.ttf`
- Create: `frontend/assets/fonts/HarmonyOS_Sans_Bold.ttf`
- Create: `frontend/assets/fonts/HarmonyOS_Sans_Black.ttf`

**Interfaces:**
- Consumes: JSON 1.0 card objects shaped like `tests/cards/fixtures/valid-multi-usage.json`.
- Produces: `normalizeDocument(document): GrammarDeck`, `normalizeCard(card): GrammarCardModel`, and `grammarDeck` mock data for rendering.

- [x] **Step 1: Write adapter tests**

Add tests named `normalizes_json_1_0_without_renaming_fields`, `preserves_multiple_usages`, and `normalizes_optional_values` with assertions for the fixture's grammar, variant, two usages, source display, review status, `null`, and empty arrays.

- [x] **Step 2: Run the tests and verify they fail**

Run: `node --test frontend/tests/card-model.test.js`

Expected: FAIL because `frontend/lib/card-model.js` does not exist.

- [x] **Step 3: Implement the data boundary**

Create `normalizeDocument(document)` and `normalizeCard(card)` as pure functions that validate required display fields, preserve optional values, and return immutable presentation-ready objects. Add five representative cards: the supplied multi-usage fixture, a complete card, a sparse card, a `needs_review` card, and a long-content card.

- [x] **Step 4: Add the semantic page shell and local fonts**

Create `index.html` with correct language, viewport, title, description, embedded SVG favicon, a single `#app` mount point, and a module script for `app.js`. Copy the five requested HarmonyOS Sans font weights from the user-provided font directory.

- [x] **Step 5: Run adapter tests**

Run: `node --test frontend/tests/card-model.test.js`

Expected: PASS.

- [x] **Step 6: Commit**

```bash
git add frontend/index.html frontend/package.json frontend/data frontend/lib frontend/tests frontend/assets/fonts
git commit -m "feat: add grammar card frontend data foundation"
```

### Task 2: Conditional Card Rendering

**Files:**
- Create: `frontend/components/grammar-card.js`
- Create: `frontend/components/top-bar.js`
- Create: `frontend/components/icons.js`
- Create: `frontend/tests/grammar-card.test.js`

**Interfaces:**
- Consumes: `GrammarCardModel` and `{ current: number, total: number }` from Task 1.
- Produces: `renderGrammarCard(card): string` and `renderTopBar(progress): string` HTML strings containing stable `data-role` selectors.

- [x] **Step 1: Write rendering tests**

Add tests named `renders_grammar_as_primary_heading`, `renders_all_usages_in_one_article`, `omits_empty_optional_sections`, `omits_example_wrapper_when_both_values_are_missing`, and `shows_review_notice_only_for_needs_review`. Assert using stable `data-role` selectors and the exact fixture content.

- [x] **Step 2: Run the tests and verify they fail**

Run: `node --test frontend/tests/grammar-card.test.js`

Expected: FAIL because the rendering modules do not exist.

- [x] **Step 3: Implement accessible rendering components**

Implement HTML escaping and the two render functions. Use one `<article>` per grammar card, one section per usage, semantic headings, accessible icon-button labels, Japanese language markers on Japanese examples, and no markup for absent optional sections.

- [x] **Step 4: Run all rendering and adapter tests**

Run: `node --test frontend/tests/*.test.js`

Expected: PASS.

- [x] **Step 5: Commit**

```bash
git add frontend/components frontend/tests/grammar-card.test.js
git commit -m "feat: render grammar card content conditionally"
```

### Task 3: Navigation and Swipe Interaction

**Files:**
- Create: `frontend/lib/navigation.js`
- Create: `frontend/app.js`
- Create: `frontend/tests/navigation.test.js`

**Interfaces:**
- Consumes: `grammarDeck`, `renderGrammarCard(card)`, and `renderTopBar(progress)`.
- Produces: `nextIndex(index, length, direction): number`, `resolveSwipe(deltaX, threshold): -1 | 0 | 1`, and a mounted interactive card page.

- [x] **Step 1: Write navigation tests**

Add tests named `wraps_forward_at_last_card`, `wraps_backward_at_first_card`, `ignores_drag_below_threshold`, and `maps_left_and_right_swipes_to_opposite_directions`. Pin the swipe threshold at 56px.

- [x] **Step 2: Run the tests and verify they fail**

Run: `node --test frontend/tests/navigation.test.js`

Expected: FAIL because `frontend/lib/navigation.js` does not exist.

- [x] **Step 3: Implement pure navigation helpers**

Implement `nextIndex(index, length, direction)` with circular navigation and `resolveSwipe(deltaX, threshold = 56)` returning a direction only when the threshold is met.

- [x] **Step 4: Mount the interactive page**

Implement `app.js` to render the current card, wire previous/next buttons, keyboard arrows, and Pointer Events, update progress, animate the outgoing direction, and avoid hijacking vertical scrolling.

- [x] **Step 5: Run all tests**

Run: `node --test frontend/tests/*.test.js`

Expected: PASS.

- [x] **Step 6: Commit**

```bash
git add frontend/app.js frontend/lib/navigation.js frontend/tests/navigation.test.js
git commit -m "feat: add card navigation and swipe gestures"
```

### Task 4: Mobile Visual System and Browser Verification

**Files:**
- Create: `frontend/styles/tokens.css`
- Create: `frontend/styles/app.css`
- Modify: `frontend/index.html`
- Modify: `frontend/app.js`

**Interfaces:**
- Consumes: stable class names and `data-role` selectors from Tasks 2–3.
- Produces: a complete responsive page served at `http://127.0.0.1:4173/frontend/`.

- [x] **Step 1: Add design tokens and font mapping**

Define `@font-face` rules for Light 300, Regular 400, Medium 500, Bold 700, and Black 900. Define semantic color, type, spacing, radius, border, shadow, motion, and safe-area tokens in `:root`.

- [x] **Step 2: Style the iPhone-first page**

Implement the paper background, dark-green typography, saturated-pink celebration accents, centered top bar, card-stack depth, clear content hierarchy, usage dividers, example treatment, notes panel, source chip, review notice, swipe hint, and 44px minimum controls.

- [x] **Step 3: Add responsive and motion safeguards**

Support 375–430px widths without horizontal overflow, center a bounded mobile canvas on larger windows, preserve readable long content, include safe-area padding, and disable nonessential animation under `prefers-reduced-motion`.

- [x] **Step 4: Run automated verification**

Run: `node --test frontend/tests/*.test.js`

Expected: PASS.

- [x] **Step 5: Start the local preview**

Run: `python -m http.server 4173 --bind 127.0.0.1`

Expected: `http://127.0.0.1:4173/frontend/` returns the grammar-card page without console or network errors.

- [x] **Step 6: Verify representative browser states**

Inspect the supplied multi-usage card, sparse card, review card, and long-content card at 375×812 and 430×932. Confirm font loading, conditional sections, vertical scrolling, keyboard/button navigation, swipe behavior, reduced-motion behavior, and no horizontal overflow.

- [x] **Step 7: Commit**

```bash
git add frontend/styles frontend/index.html frontend/app.js
git commit -m "feat: finish mobile grammar card visual design"
```

### Task 5: Final Project Documentation and Full Verification

**Files:**
- Create: `frontend/README.md`
- Modify: `docs/superpowers/plans/2026-09-29-mobile-grammar-card-ui.md`

**Interfaces:**
- Consumes: the completed static frontend.
- Produces: repeatable preview instructions and a checked implementation plan.

- [x] **Step 1: Document preview and architecture**

Describe how to start the local server, where mock data lives, where theme tokens live, how optional fields are hidden, and how a future API should replace only the data import.

- [x] **Step 2: Run final tests and repository checks**

Run: `node --test frontend/tests/*.test.js`

Expected: all tests PASS.

Run: `git diff --check`

Expected: no whitespace errors.

- [x] **Step 3: Mark completed plan checkboxes and commit documentation**

```bash
git add frontend/README.md docs/superpowers/plans/2026-09-29-mobile-grammar-card-ui.md
git commit -m "docs: add grammar card preview guide"
```

