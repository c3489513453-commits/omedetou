# Learning Pasture Design QA

Date: 2026-10-06

## Evidence

- Source visual truth: `C:\Users\LENOVO\AppData\Local\Temp\codex-clipboard-fa897c90-3651-4969-87e4-24163f8d6aba.png`
- Source pixels: 736 × 1009.
- Implementation: `http://127.0.0.1:42731/frontend/#/learning`
- Implementation screenshot: Codex in-app Browser tab 2 capture on 2026-10-06 (tool-managed capture; no filesystem export was available).
- App canvas: 430 CSS px wide in the captured desktop preview; device scale factor managed by the in-app Browser.
- State: learning page, N2 selected, five sheep visible, three learning actions and bottom navigation visible.

## Full-view comparison

The implementation preserves the reference's muted sage/olive paper-collage landscape, distant ochre-roof cottage, rolling fields, footpath, plants, rocks and calm pastoral tone. The source calendar, month/year copy, footnotes and vertical watermark are absent. The interactive layer uses five sheep across one readable left-to-right sequence; N2 visibly receives the dark-green label and outline treatment. A tall deep-green knowledge-card action sits left of stacked pink meaning-practice and ochre connection-practice actions.

## Focused-region comparison

The sheep and action region was inspected separately because it contains the new interaction states. Sheep retain transparent edges without rectangular backgrounds; labels remain readable over the illustration; the selected outline follows the sheep alpha edge. The two capsules contain only the requested feature names. No additional focused crop was needed for the distant scenery because it is decorative and clearly legible in the full view.

## Required fidelity surfaces

- Fonts and typography: concise level labels and bold capsule copy remain legible; no calendar typography survives from the source.
- Spacing and layout rhythm: the pasture owns the available learning area; sheep form a single five-item sequence; actions stay above the 50px navigation without overflow.
- Colors and visual tokens: illustration palette matches the source; selection and knowledge-card action use deep green, meaning practice uses the existing pink family, and connection practice uses the cottage-roof ochre.
- Image quality and asset fidelity: generated raster background and transparent sheep are used directly; no CSS-drawn illustration or placeholder replaces visible artwork.
- Copy and content: only N1–N5 and the three feature names appear in the learning content; explanatory copy, calendar copy and watermark are removed.

## Interaction evidence

- Five sheep controls rendered.
- Selecting N2 updated the shared level and remained selected after leaving embedded meaning practice.
- Meaning practice opened directly on an N2 question without a second level selector; its exit returned to the learning home.
- Connection practice navigated to `#/learning/connection-practice` and displayed the planned placeholder.
- Bottom navigation remained approximately 50px high on learning and non-learning routes; learning uses a translucent `blur(14px)` backdrop while other routes retain the neutral shell.
- Complete Node regression: 146 passed, 0 failed.
- Browser console contained no warnings or errors.

## Findings

No actionable P0, P1 or P2 differences remain against the user-approved adaptation. Reusing one sheep asset with mirrored and staggered instances is an intentional implementation choice that preserves a coherent flock while keeping every animal independently selectable.

## Comparison history

- Initial implementation capture: verified five sheep, two capsule actions and clean background; no blocking mismatch found.
- Three-mode capture: verified the left-one/right-two action layout, blurred integrated navigation and higher flock position.
- Interaction-state capture: selected N2, entered embedded practice without a selector, returned with N2 retained, then opened connection-practice placeholder.

## Follow-up polish

- P3: future illustration iterations may introduce additional sheep poses if the user wants a less uniform flock.

## Implementation checklist

- [x] Remove calendar, watermark and original sheep from the background.
- [x] Render five independently selectable sheep in N1–N5 order.
- [x] Show a deep-green selected state.
- [x] Replace explanatory feature cards with a three-action left-one/right-two layout.
- [x] Blend the compact public bottom navigation into the learning artwork.
- [x] Reuse the shared level in embedded meaning practice without a second selector.
- [x] Verify primary interaction and full automated regression.

## 2026-10-07 Frosted actions and navigation update

### Evidence

- Frosted action source: `C:\Users\LENOVO\AppData\Local\Temp\codex-clipboard-d246928d-96f7-442b-9ae7-3f3e5e46c0bf.png` (595 × 563).
- Navigation source: `C:\Users\LENOVO\AppData\Local\Temp\codex-clipboard-40d1670c-63b3-4f2e-8c54-fe8df9a5b89a.png` (651 × 99).
- Implementation screenshot: Codex in-app Browser tab 2 capture on 2026-10-07; the browser surface did not provide a filesystem export path.
- Browser viewport: 870 × 668 CSS px, device pixel ratio 1.25; centered App canvas: 430 × 668 CSS px.
- State: learning page, N4 selected, five sheep, three learning actions and bottom navigation visible.

### Comparison

The action group keeps the approved left-one/right-two composition while adopting the reference's warm ivory glass, white edge, soft green-gray type and restrained elevation. The knowledge-card surface carries the larger book icon, title, arrow and `学习 · 积累 · 成长` line; the two compact right actions use matching line weight, surface, radius and arrows. The navigation follows the second reference with icon-label stacks, a neutral frosted strip, selected oval and short dark-green underline.

The focused action and navigation regions were large enough for direct inspection, so no additional crop was required. The pasture and sheep remain sharp and unobstructed. HarmonyOS Sans preserves the product typography; all copy stays legible without wrapping. Warm ivory surfaces, olive-gray icons and soft green selection align with the source palette. The implementation intentionally omits the decorative botanical corner flourish to keep both compact right-hand cards consistent.

### Interaction and regression

- N1–N5 selection, all three routes and shared level behavior remain intact.
- The first browser pass exposed an existing P1 dead end when a selected level had no knowledge cards.
- The empty state now includes `返回学习首页`; the same N4 path returned successfully to `#/learning`.
- Browser console check returned no warnings or errors.
- Complete Node regression: 149 passed, 0 failed.

### Findings and history

No actionable P0, P1 or P2 differences remain. The earlier P1 empty-state dead end was fixed and verified in the second browser pass. P3: a future asset pass may add a botanical corner ornament if desired.

final result: passed
