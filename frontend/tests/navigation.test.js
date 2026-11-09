import test from "node:test";
import assert from "node:assert/strict";

import { getPostNavigationEffect, nextIndex, nextPanelIndex, resolveSwipe, resolveCardSwipe } from "../lib/navigation.js";
import { readFileSync } from "node:fs";

const appSource = readFileSync(new URL("../app.js", import.meta.url), "utf8");

test("wraps_forward_at_last_card", () => {
  assert.equal(nextIndex(4, 5, 1), 0);
});

test("wraps_backward_at_first_card", () => {
  assert.equal(nextIndex(0, 5, -1), 4);
});

test("ignores_drag_below_threshold", () => {
  assert.equal(resolveSwipe(55), 0);
  assert.equal(resolveSwipe(-55), 0);
});

test("maps_left_and_right_swipes_to_opposite_directions", () => {
  assert.equal(resolveSwipe(-56), 1);
  assert.equal(resolveSwipe(56), -1);
});

test("resets_card_reading_position_after_swipe_navigation", () => {
  assert.deepEqual(getPostNavigationEffect(null), {
    focusAction: null,
    scrollTop: 0
  });
});

test("moves_between_example_and_notes_panel_pages", () => {
  assert.equal(nextPanelIndex(0, 2, 1), 1);
  assert.equal(nextPanelIndex(1, 2, -1), 0);
  assert.equal(nextPanelIndex(1, 2, 1), 1);
});

test("swapping_cards_does_not_wait_for_an_exit_animation", () => {
  assert.doesNotMatch(appSource, /is-leaving-left|is-leaving-right/);
  assert.doesNotMatch(appSource, /setTimeout\s*\(/);
});

test("swapping_cards_does_not_add_content_animation_state", () => {
  assert.doesNotMatch(appSource, /animateContent|is-content-entering/);
});

test('card gestures advance left-to-right and go back right-to-left without changing inner-panel gestures', () => {
 assert.equal(resolveCardSwipe(80),1); assert.equal(resolveCardSwipe(-80),-1);
 assert.equal(resolveCardSwipe(20),0); assert.equal(resolveSwipe(-80),1);
});
