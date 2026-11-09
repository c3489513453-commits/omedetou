# Design QA

- Source visual truth path: `C:\Users\LENOVO\AppData\Local\Temp\codex-clipboard-731468b8-b329-417d-adb2-e2618ee6592c.png`
- Implementation: `http://127.0.0.1:8766/#/connections` and `http://127.0.0.1:8766/#/audio`
- Implementation screenshot evidence: Codex in-app browser captures from tab 1 on 2026-10-08
- Viewport: 1265 × 708 CSS px, device scale factor 1
- Source pixels: 1220 × 683; implementation pixels: 1265 × 708
- Density normalization: both compared at 1× browser/CSS density; minor viewport-width difference does not affect the tested layout
- State: connection candidate list with five items; audio default/all category with twelve pending assets across six cards

## Full-view comparison evidence

The connection candidate content now starts immediately after each checkbox and remains consistently left-aligned. The toolbar exposes selection, generate-selected, and one-click-generate-all actions without disturbing the existing status hierarchy. The audio default view exposes the same batch workflow above the card list.

## Focused region comparison evidence

The toolbar and first candidate card were checked at readable scale. Controls, labels, card padding, status badge placement, and text wrapping were visible in the full viewport, so a separate crop was not needed.

## Required fidelity surfaces

- Fonts and typography: existing project typography and hierarchy are preserved; no new font mismatch or truncation.
- Spacing and layout rhythm: candidate copy is left-aligned in a stable three-column grid; batch controls wrap responsively.
- Colors and visual tokens: existing panel, border, green primary action, muted label, and status tokens are reused.
- Image quality and asset fidelity: no image assets are present in this interface.
- Copy and content: connection and audio actions clearly distinguish selected generation from one-click generation of all pending items.

## Findings

No actionable P0, P1, or P2 differences remain.

## Comparison history

- Initial finding (P1): candidate text was visually centered and disconnected from the checkbox. Fix: changed connection rows to a three-column grid and explicitly left-aligned the content region. Post-fix evidence: browser capture shows all candidate titles, connection rules, and examples aligned to a shared left edge.
- Initial finding (P1): batch generation was not discoverable from the default audio view. Fix: exposed pending selection and batch actions on both the default and pending views, while limiting checkboxes to cards with pending assets. Post-fix evidence: browser capture shows six selectable pending cards and both batch actions.

## Primary interactions tested

- Connection candidate controls render with full-selection, generate-selected, and generate-all actions.
- Audio default view renders pending-card selection, generate-selected, and generate-all actions.
- Console errors checked: no new page errors observed during both route loads.

## Follow-up polish

No blocking follow-up polish.

final result: passed

---

# 2026-10-10 Puzzle Rewards Alignment and Seam QA

- Source visual truth path: `C:\Users\LENOVO\AppData\Local\Temp\codex-clipboard-acf5a10a-a2a9-43e8-aba8-826ab4f755c1.png` (418 × 414 px).
- Implementation: `http://127.0.0.1:4174/frontend/?puzzlePreview=1&v=feedback12#/rewards`.
- Implementation screenshot evidence: Codex in-app browser full view and focused `410 × 410` puzzle-region capture on 2026-10-10; the browser surface does not expose a filesystem screenshot path.
- Viewport: 430 × 844 CSS px for final responsive evidence; focused capture used the centered 398px board in the default 870 × 668 browser viewport.
- State: current-month preview, five acquired top-row pieces, twenty protected missing pieces.

## Full-view comparison evidence

- The puzzle is enlarged to the same `16.2–414.2px` horizontal bounds as the week row at 430px; month metadata and legend share those bounds.
- The page remains a single screen at 375, 390 and 430px with zero horizontal overflow.
- The today dot sits directly beneath the date number without changing the 44px-class target.

## Focused region comparison evidence

- The supplied screenshot showed a repeated full image in each top-row piece and isolated circular artifacts at multiple joints.
- The final focused capture shows one continuous landscape across the acquired row, complementary rounded tabs/blanks on every shared edge, and complete thin seam paths across all 25 pieces.
- Missing areas remain strongly washed out, so the source image is suggested but not clearly revealed.

## Required fidelity surfaces

- Fonts and typography: unchanged product fonts; month and progress remain aligned at `.72rem`.
- Spacing and layout rhythm: week, month, visible puzzle outline and legend share one width; no single-screen regression.
- Colors and tokens: existing pink state markers and natural puzzle palette are preserved.
- Image quality and asset fidelity: current pieces now sample the API `master_url` with compensated 5×5 positioning rather than stretching square piece crops; no repeated image or discontinuous crop remains.
- Copy and content: unchanged.

## Findings and comparison history

- P1 initial: each preview block repeated the complete image. Fix: composite-image positioning, later generalized to formal `master_url` for correct protruding-edge pixels. Post-fix: one continuous house and landscape across the acquired row.
- P1 initial: preview vertical neighbors could both be tabs or both be blanks. Fix: one parity rule for every non-flat edge plus an exhaustive 40-boundary regression test. Post-fix: all horizontal and vertical neighbors are complementary.
- P2 initial: mathematically complementary pieces did not expose a continuous visible seam. Fix: add a `.55px` SVG seam path inside each clipped piece; selected pieces hide it in favor of the existing thicker selection edge.
- No actionable P0/P1/P2 finding remains.

## Primary interactions tested

- Clicking an acquired piece selects it and shows `10月1日 / 接续练习 6 道 / 含义练习 9 道`.
- Clicking outside clears the selection.
- Console warnings/errors: 0.

## Follow-up Polish

- iPhone Safari real-device rendering remains pending.

final result: passed

---

# 2026-10-09 Puzzle Rewards Seam QA

**Comparison target**

- Source visual truth: `C:\Users\LENOVO\AppData\Local\Temp\codex-clipboard-f75f63ed-52cb-4af1-8657-91b1287dfcd3.png` (350 × 325 px, supplied reference for the interlocking seam character).
- Rendered implementation: `http://127.0.0.1:4174/frontend/?puzzlePreview=1&v=feedback10#/rewards` (Codex in-app browser capture; the browser surface does not expose a filesystem screenshot path).
- Comparison viewport: 390 × 844 CSS px at browser density; additional responsive checks at 375 × 844 and 430 × 844.
- State: current-month preview with 5 acquired pieces and 20 missing-piece shadows.

**Full-view comparison evidence**

- The implementation now carries the reference's defining visual feature: narrow-necked, rounded tabs and matching rounded blanks, rather than a repeated generic cross-shaped cutout.
- The product keeps its own established colors, typography, square monthly image and navigation; the reference was used only for seam geometry, not copied as page styling or content.
- The month row, board and legend share one measured width. At 390 px their left/right bounds are `19.2 / 371.2`; the final “获得拼图” content edge is also `371.2`.
- Vertical rhythm uses responsive row gaps while preserving a single-screen layout.

**Focused region comparison evidence**

- Focused inspection of the acquired top row confirms rounded outward tabs and inward blanks with complementary neighboring edges.
- Missing pieces retain the same silhouettes at low opacity, so the unearned area communicates the future puzzle without revealing a clear source image.

**Required fidelity surfaces**

- Fonts and typography: unchanged product fonts and existing hierarchy; no wrapping or truncation introduced.
- Spacing and layout rhythm: responsive gaps added; month, board and legend boundaries are aligned exactly.
- Colors and tokens: existing celebration pink and puzzle green/orange semantics preserved.
- Image quality and asset fidelity: formal/preview puzzle images remain unchanged; vector clip paths preserve sharp curves at all checked widths.
- Copy and content: no product copy changed.

**Findings**

- No actionable P0/P1/P2 mismatch remains for the requested seam character, breathing room, or alignment.

**Open Questions**

- iPhone Safari real-device rendering remains unverified; the implementation uses SVG `clipPathUnits="objectBoundingBox"`, which is supported by current iPhone Safari but still requires the planned physical-device pass.

**Implementation Checklist**

- [x] Rounded topology-aware tabs and blanks.
- [x] Shared horizontal alignment width.
- [x] Responsive vertical breathing room.
- [x] 375/390/430 px single-screen checks.
- [x] Console error/warning check.

**Comparison history**

- Initial state: every piece used one generic symmetric clip path, so backend edge directions were not represented.
- Fix: generated an object-bounding-box path from each piece's `flat/tab/blank` edge values and applied it through a per-piece SVG clip definition.
- Post-fix evidence: current-month top row visibly alternates complementary rounded tabs/blanks; automated topology and layout tests pass.

**Follow-up Polish**

- Unified current/history board geometry at the completed-month size: `398×398px` and `18.4px` computed radius at 430px.
- Month metadata, board and after-board row share exact `16.2–414.2px` bounds at 430px.
- Selected learning details now sit below the board, omit the date and stay on one line without covering the image.
- Existing complementary seam paths and `.55px` default seam rendering were intentionally left unchanged.
- September preview uses the supplied sheep landscape as its real board background; the full image remains recognizable through the protected overlay instead of becoming a blank color block.
- August `0/25` and July `8/25` preview states are reachable by the existing board swipe interaction.
- Protected history overlays use `.52` image protection and a `.62` calendar surface; calendar text and marks remain readable while the underlying image remains visible.
- Follow-up correction replaces the single full-board history overlay with the same per-piece acquired/missing treatment used by the current month. July visibly renders 8 clear pieces and 17 masked pieces; September renders 11 clear and 14 masked pieces.

final result: passed
