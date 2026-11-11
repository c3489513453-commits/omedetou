import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { renderPersonalPage } from '../components/personal-center.js';
import { renderAppShell } from '../components/app-shell.js';

const css = readFileSync(new URL("../styles/app.css", import.meta.url), "utf8");

test('learning uses a scoped selection color for sheep and keeps an opaque navigation', () => {
  assert.match(css, /\.app-shell\.app-shell--route-learning\s*\{[^}]*--color-learning-selection:\s*#[0-9a-f]{6}/i);
  assert.match(css, /\.app-shell--route-learning \.learning-action\[aria-pressed="true"\] \.learning-action__sheep\s*\{[^}]*drop-shadow\(2px 0 0 var\(--color-learning-selection\)/);
  assert.match(css, /\.app-shell--route-learning \.learning-book-feature__progress span\s*\{[^}]*background:\s*(?:var\(--color-(?:learning-selection|accent-deep)\)|#[0-9a-f]{6})/i);
  assert.match(css, /\.app-shell--route-learning \.bottom-nav\s*\{[^}]*background:\s*var\(--color-surface-card\)/);
});

test("rewards and personal retain paper texture while learning restores its previous background", () => {
  assert.match(css, /\.app-shell\.app-shell--navigation\s*\{[^}]*paper-texture-background\.png[^}]*background-size:\s*cover[^}]*background-position:\s*center[^}]*background-repeat:\s*no-repeat/);
  assert.match(css, /\.app-shell\.app-shell--route-learning\s*\{[^}]*pink-pastoral-2026-11-05-v2\.png/);
  assert.match(css, /\.bottom-nav,\s*\.app-shell--route-learning \.bottom-nav\s*\{[^}]*background:\s*var\(--color-surface-card\)/);
});

test("selected book and four practice actions fit the learning layout", () => {
  assert.match(css, /\.learning-book-feature\s*\{[^}]*min-height:\s*142px/);
  assert.match(css, /\.learning-book-feature\s*\{[^}]*grid-template-columns:\s*minmax\(0, 28%\) minmax\(0, 1fr\)/);
  assert.match(css, /\.learning-book-feature__levels\s*\{[^}]*grid-template-columns:\s*repeat\(5, minmax\(0, 1fr\)\)/);
  assert.match(css, /\.learning-actions__track\s*\{[^}]*grid-template-columns:\s*repeat\(4, minmax\(0, 1fr\)\)/);
  assert.match(css, /\.learning-book-feature__heading h2\s*\{[^}]*overflow-wrap:\s*anywhere/);
  assert.match(css, /\.learning-action:focus-visible\s*\{[^}]*outline:/);
  assert.match(css, /\.bottom-nav button\[aria-current="page"\]::after\s*\{[^}]*background:\s*currentColor/);
  assert.match(css, /\.bottom-nav__icon\s*\{[^}]*width:/);
});

test("page_is_fixed_to_viewport_and_card_owns_vertical_scrolling", () => {
  assert.match(css, /body\s*\{[\s\S]*?overflow:\s*hidden/);
  assert.match(css, /\.app-shell\s*\{[\s\S]*?height:\s*100svh/);
  assert.match(css, /\.card-stage\s*\{[\s\S]*?min-height:\s*0/);
  assert.match(css, /\.grammar-card\s*\{[\s\S]*?overflow-y:\s*auto/);
});

test('phone card frames sit centrally without shrinking answer targets', () => {
  assert.match(css, /@media\s*\(max-width:\s*430px\)\s*\{[\s\S]*?\.app-shell--card-browser \.card-stage\s*\{[^}]*padding-block:\s*clamp\(1rem, 2.5svh, 1.5rem\)/);
  assert.match(css, /\.app-shell--card-browser \.grammar-card:not\(\.grammar-card--preview\) \.grammar-card__header\s*\{[^}]*padding:\s*1\.1rem 1\.35rem 1rem/);
  assert.match(css, /\.app-shell--card-browser \.grammar-card__content\s*\{[^}]*padding-inline:\s*1\.35rem/);
  assert.match(css, /\.meaning-question-card \.practice-option\s*\{[^}]*min-height:\s*48px/);
  assert.match(css, /\.connection-question-card \.practice-option\s*\{[^}]*min-height:\s*clamp\(3.8rem, 9.5svh, 5.2rem\)/);
});

test('phone grammar details center as one group and overflow stays scrollable from the top', () => {
  assert.match(css, /\.app-shell--card-browser \.grammar-card\[data-role="grammar-card"\]:not\(\.grammar-card--preview\)\s*\{[^}]*display:\s*flex[^}]*flex-direction:\s*column/);
  assert.match(css, /\.app-shell--card-browser \.grammar-card\[data-role="grammar-card"\]:not\(\.grammar-card--preview\) > \.grammar-card__header\s*\{[^}]*flex-shrink:\s*0[^}]*margin-top:\s*auto/);
  assert.match(css, /\.app-shell--card-browser \.grammar-card\[data-role="grammar-card"\]:not\(\.grammar-card--preview\) > \.grammar-card__content\s*\{[^}]*flex-shrink:\s*0[^}]*margin-bottom:\s*auto/);
});

test("top_controls_are_compact_without_shadows", () => {
  assert.match(css, /\.icon-button\s*\{[\s\S]*?width:\s*44px[\s\S]*?height:\s*44px/);
  assert.match(css, /\.icon-button\s*\{[\s\S]*?box-shadow:\s*none/);
});

test("grammar_titles_stay_on_one_line_inside_the_fixed_card_width", () => {
  const titleBlock = css.match(/\.grammar-card h1\s*\{([^}]*)\}/)?.[1] ?? "";

  assert.match(css, /\.card-stack\s*\{[\s\S]*?min-width:\s*0/);
  assert.match(css, /\.card-motion\s*\{[\s\S]*?min-width:\s*0/);
  assert.match(css, /\.grammar-card\s*\{[\s\S]*?width:\s*100%[\s\S]*?max-width:\s*100%/);
  assert.match(titleBlock, /white-space:\s*nowrap/);
  assert.match(titleBlock, /overflow:\s*hidden/);
  assert.match(css, /\.grammar-title--long\s*\{[\s\S]*?font-size:/);
});

test("grammar_reading_matches_variant_size_and_variants_align_on_the_first_text_baseline", () => {
  assert.match(css, /\.grammar-reading\s*\{[\s\S]*?font-size:\s*0\.77rem/);
  assert.match(css, /\.grammar-reading-row\s*\{[\s\S]*?display:\s*flex[\s\S]*?align-items:\s*center/);
  assert.match(css, /\.grammar-audio-button\s*\{[\s\S]*?width:\s*1\.5rem[\s\S]*?height:\s*1\.5rem/);
  assert.match(css, /\.variants\s*\{[\s\S]*?align-items:\s*baseline/);
  assert.match(css, /\.variant-pill\s*\{[\s\S]*?line-height:\s*1\.35/);
});

test("narrow_breakpoint_preserves_fixed_detail_columns", () => {
  const narrowBlock = css.match(/@media \(max-width: 370px\) \{([\s\S]*?)\n\}/)?.[1] ?? "";

  assert.doesNotMatch(narrowBlock, /\.detail-row/);
  assert.match(css, /\.detail-row\s*\{[\s\S]*?grid-template-columns:\s*3\.4rem minmax\(0, 1fr\)/);
});

test("variants_and_details_share_one_label_column", () => {
  assert.match(css, /\.variants\s*\{[\s\S]*?grid-template-columns:\s*2\.6rem minmax\(0, 1fr\)/);
  assert.match(css, /\.detail-row--connection\s*\{[\s\S]*?grid-template-columns:\s*2\.6rem minmax\(0, 1fr\)/);
  assert.match(css, /\.detail-row--collocations\s*\{[\s\S]*?grid-template-columns:\s*3\.4rem minmax\(0, 1fr\)/);
});

test("variants_are_plain_text_and_connection_matches_their_type_scale", () => {
  const variantBlock = css.match(/\.variant-pill,?[\s\S]*?\{([^}]*)\}/)?.[1] ?? "";
  const connectionBlock = css.match(/\.detail-row > p:last-child\s*\{([^}]*)\}/)?.[1] ?? "";

  assert.match(variantBlock, /background:\s*transparent/);
  assert.match(variantBlock, /font-size:\s*0\.77rem/);
  assert.match(connectionBlock, /font-size:\s*0\.77rem/);
  assert.match(css, /\.detail-row--connection\s*\{[\s\S]*?align-items:\s*baseline/);
  assert.match(css, /\.detail-row--connection \.field-label\s*\{[\s\S]*?font-size:\s*0\.77rem[\s\S]*?font-weight:\s*500[\s\S]*?line-height:\s*1\.35/);
});

test("example_audio_button_sits_inline_at_the_sentence_end", () => {
  assert.match(css, /\.example-audio-button\s*\{[\s\S]*?display:\s*inline-grid[\s\S]*?vertical-align:\s*middle/);
  assert.match(css, /\.example-audio-button\s*\{[\s\S]*?min-width:\s*2rem[\s\S]*?min-height:\s*2rem/);
});

test("playing_audio_animates_only_the_two_sound_waves_without_a_color_block", () => {
  const playingBlock = css.match(/\.grammar-audio-button\.is-playing,[\s\S]*?\.example-audio-button\.is-playing\s*\{([^}]*)\}/)?.[1] ?? "";

  assert.doesNotMatch(playingBlock, /background:/);
  assert.match(css, /\.is-playing \.audio-wave--near\s*\{[^}]*animation:/);
  assert.match(css, /\.is-playing \.audio-wave--far\s*\{[^}]*animation:/);
  assert.match(css, /@keyframes audio-wave-pulse/);
});

test("example_grammar_highlights_use_the_existing_pink_underline_treatment", () => {
  assert.match(css, /\.example-grammar-highlight\s*\{[\s\S]*?background:\s*transparent[\s\S]*?color:\s*var\(--color-accent-celebration\)[\s\S]*?text-decoration-line:\s*underline/);
});

test("meaning_text_fills_each_line_without_preserving_punctuation_groups", () => {
  assert.match(css, /\.meaning__text\s*\{[\s\S]*?line-break:\s*anywhere[\s\S]*?word-break:\s*break-all/);
});

test("card_progress_uses_the_first_grid_row_and_brand_uses_footer_row", () => {
  assert.match(css, /\.top-bar__title-group\s*\{[^}]*grid-row:\s*1/);
  assert.match(css, /\.learning-progress\s*\{[^}]*height:/);
  assert.match(css, /\.app-brand\s*\{/);
});

test("usage_numbers_do_not_indent_the_usage_body", () => {
  const numberedBlock = css.match(/\.usage--numbered\s*\{([^}]*)\}/)?.[1] ?? "";
  const numberBlock = css.match(/\.usage__number\s*\{([^}]*)\}/)?.[1] ?? "";

  assert.doesNotMatch(numberedBlock, /grid-template-columns/);
  assert.match(css, /\.usage__heading\s*\{[\s\S]*?display:\s*flex/);
  assert.match(css, /\.usage__number\s*\{[\s\S]*?background:\s*transparent/);
  assert.match(css, /\.usage__number\s*\{[\s\S]*?color:\s*var\(--color-ink-primary\)[\s\S]*?font-size:\s*1\.26rem/);
  assert.doesNotMatch(numberBlock, /border-radius/);
});

test("example_panel_has_no_corner_ring_decoration", () => {
  assert.doesNotMatch(css, /\.study-panel::after/);
});

test("card_scrolls_without_a_visible_scrollbar", () => {
  assert.match(css, /\.grammar-card\s*\{[\s\S]*?scrollbar-width:\s*none/);
  assert.match(css, /\.grammar-card::-webkit-scrollbar\s*\{[\s\S]*?display:\s*none/);
});

test("card_navigation_keeps_the_card_surface_stationary", () => {
  assert.doesNotMatch(css, /\.card-motion\.is-leaving-(?:left|right)/);
  assert.doesNotMatch(css, /\.card-motion\s*\{[^}]*transition:/s);
});

test("card_navigation_has_no_content_transition", () => {
  assert.doesNotMatch(css, /is-content-entering|card-content-enter/);
});

test("meaning practice reuses the established semantic color tokens", () => {
  assert.match(css, /\.practice-shell\s*\{[\s\S]*?background:\s*var\(--color-background-paper\)/);
  assert.match(css, /\.practice-level,[\s\S]*?background:\s*var\(--color-surface-card\)/);
  assert.match(css, /\.practice-primary\s*\{[\s\S]*?background:\s*var\(--color-ink-primary\)/);
  assert.doesNotMatch(css, /--color-(?:page|text-muted|border|card|text|accent),/);
});

test('personal pages share one shell navigation and keep their controls within the scrollable content', () => {
  for (const route of ['me', 'profile', 'settings', 'security', 'clear-learning-data', 'delete-account', 'about']) {
    const html = renderAppShell(renderPersonalPage(route, { phase: 'loading' }), { route });
    assert.equal((html.match(/<nav/g) ?? []).length, 1);
    assert.match(html, /<main[^>]*>[\s\S]*personal-page[\s\S]*<\/main><nav/);
    assert.match(html, /data-route="me" aria-current="page"/);
  }
});

test('personal controls and avatars use shared tokens, touch sizing and responsive grid without widening the canvas', () => {
  assert.match(css, /\.personal-page\s*\{[^}]*min-width:\s*0[^}]*padding-bottom:\s*max\([^}]*safe-area-inset-bottom/s);
  assert.match(css, /\.personal-page button,[\s\S]*?min-height:\s*44px/);
  assert.match(css, /\.personal-avatars\s*\{[^}]*grid-template-columns:\s*repeat\(3,\s*minmax\(0,\s*1fr\)\)/s);
  for (let index = 1; index <= 6; index++) assert.match(css, new RegExp(`\\.personal-avatar--avatar_0${index}\\s*\\{[^}]*var\\(--color-`));
});

test('progress count is plain text without a separate capsule background', () => {
  const rule = css.match(/\.learning-progress__value\s*\{([^}]*)\}/)?.[1] ?? '';
  assert.match(rule, /color:\s*var\(--color-ink-primary\)/);
  assert.doesNotMatch(rule, /background:|border-radius:/);
});

test('one translucent textbook frame contains a transparent cover and information area', () => {
  assert.match(css, /\.learning-book-feature\s*\{[^}]*border-radius:\s*var\(--radius-md\)[^}]*background:\s*rgba\(255,253,246,\.68\)/);
  assert.match(css, /\.learning-book-feature__details\s*\{[^}]*border:\s*0[^}]*background:\s*transparent/);
  assert.match(css, /\.learning-book-feature__cover\s*\{[^}]*border:\s*0[^}]*background:\s*transparent/);
  assert.match(css, /\.learning-book-feature__cover-art\s*\{[^}]*background:\s*var\(--color-accent-celebration\)/);
  assert.match(css, /\.learning-book-feature__cover-art img\s*\{[^}]*filter:\s*grayscale\(1\) contrast\(1.15\) brightness\(1.08\)[^}]*mix-blend-mode:\s*screen/);
});

test('meaning answers use their natural height and borrow remaining prompt space without a scrollbar', () => {
  assert.match(css, /\.meaning-question-card\s*\{[^}]*grid-template-rows:\s*minmax\(0, 1fr\) auto/);
  assert.match(css, /\.meaning-question-card__answers\s*\{[^}]*overflow:\s*visible/);
  assert.match(css, /\.meaning-practice-shell \.card-stage\s*\{[^}]*touch-action:\s*pan-y/);
});

test('connection card sentences wrap instead of inheriting the one-line grammar heading', () => {
 assert.match(css, /\.connection-question-card h1\s*\{[^}]*white-space:\s*normal[^}]*overflow:\s*visible/);
 assert.match(css, /\.connection-question-card__answers\s*\{[^}]*overflow-y:\s*auto/);
});

test('connection translation stays visually small while answer rows gain height', () => {
 assert.match(css, /\.connection-question-card \.connection-translation-toggle\s*\{[^}]*width:\s*17px[^}]*height:\s*17px[^}]*margin-top:\s*1.36px[^}]*font-size:\s*\.7rem/);
 assert.match(css, /\.connection-question-card \.connection-practice-translation\s*\{[^}]*font-size:\s*\.85rem/);
 assert.match(css, /\.connection-question-card \.connection-translation-toggle::after\s*\{[^}]*inset:\s*-\.85rem/);
 assert.match(css, /\.connection-question-card \.practice-option\s*\{[^}]*min-height:\s*clamp\(3.8rem, 9.5svh, 5.2rem\)/);
});

test('meaning hint and feedback slots keep prompt and options stable before and after an error', () => {
 assert.match(css, /\.meaning-question-card \.practice-hint-slot\s*\{[^}]*flex:\s*0 0 clamp\(3.5rem, 9svh, 4.5rem\)[^}]*overflow-y:\s*auto/);
 assert.match(css, /\.meaning-question-card \.practice-option\s*\{[^}]*grid-template-columns:\s*18px minmax\(0, 1fr\) 1rem/);
});
