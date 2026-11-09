import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const css = readFileSync(new URL("../styles/tokens.css", import.meta.url), "utf8");

function rgb(hex) {
  return hex.match(/[0-9a-f]{2}/gi).map((value) => Number.parseInt(value, 16) / 255);
}

function luminance(hex) {
  const [r, g, b] = rgb(hex).map((channel) =>
    channel <= 0.04045 ? channel / 12.92 : ((channel + 0.055) / 1.055) ** 2.4
  );
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

function contrast(foreground, background) {
  const light = Math.max(luminance(foreground), luminance(background));
  const dark = Math.min(luminance(foreground), luminance(background));
  return (light + 0.05) / (dark + 0.05);
}

function token(name) {
  return css.match(new RegExp(`--${name}:\\s*(#[0-9a-f]{6})`, "i"))?.[1];
}

test("muted_annotations_meet_normal_text_contrast_on_page_and_card", () => {
  const muted = token("color-ink-muted");

  assert.ok(contrast(muted, token("color-surface-card")) >= 4.5);
  assert.ok(contrast(muted, token("color-background-paper")) >= 4.5);
});
