# Practice card layout implementation plan

**Goal:** Unify practice headers and give meaning practice a two-section card with completed-history swiping.
**Architecture:** Extend the existing top bar and card stage; reuse them in practice renderers. Keep completed-history browsing separate from the answering session and backend progress.
**Tech Stack:** Existing JavaScript modules, CSS tokens, node:test, formal local API.

- [x] Add failing renderer/header and bounded-history regression tests.
- [x] Reuse top-bar.js in meaning, connection and comprehensive stages; retain accessible previous-card actions as icon-only controls.
- [x] Extract the existing card-stage markup for reuse, style meaning prompt/options as two card sections.
- [x] Add pointer/keyboard navigation for completed meaning history, suppress swipe-generated clicks and exclude nested study-panel/audio controls.
- [x] Run targeted and full frontend tests; validate real routes at 375/390/430px. Update handoff. Leave uncommitted for visual acceptance.
