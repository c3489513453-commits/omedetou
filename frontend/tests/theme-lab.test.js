import test from "node:test";
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import {
  THEME_ROUTES,
  THEME_TOKENS,
  applyThemeValues,
  formatThemeParameters,
  normalizeThemeValues,
} from "../lib/theme-lab.js";

test("theme lab exposes only the five approved learning routes", () => {
  assert.deepEqual(THEME_ROUTES, [
    { id: "learning", label: "学习首页", hash: "#/learning" },
    { id: "cards", label: "知识卡片", hash: "#/learning/cards" },
    { id: "meaning-practice", label: "含义练习", hash: "#/learning/meaning-practice" },
    { id: "connection-practice", label: "接续练习", hash: "#/learning/connection-practice" },
    { id: "comprehensive", label: "综合练习", hash: "#/learning/comprehensive" },
  ]);
});

test("theme values keep only approved tokens and normalize hex colors", () => {
  const values = normalizeThemeValues({
    "--color-surface-card": "#aBcDeF",
    "--color-accent-deep": "#123456",
    "--not-a-theme-token": "#000000",
    "--color-ink-primary": "red",
  }, THEME_TOKENS);

  assert.deepEqual(values, {
    "--color-surface-card": "#ABCDEF",
    "--color-accent-deep": "#123456",
  });
});

test("theme values apply to the real preview style and format the same parameters", () => {
  const applied = [];
  const values = {
    "--color-background-paper": "#F3EEE2",
    "--color-accent-celebration": "#EC5C9C",
  };

  applyThemeValues({ setProperty: (token, value) => applied.push([token, value]) }, values);

  assert.deepEqual(applied, [
    ["--color-background-paper", "#F3EEE2"],
    ["--color-accent-celebration", "#EC5C9C"],
  ]);
  assert.equal(formatThemeParameters(values), "--color-background-paper: #F3EEE2;\n--color-accent-celebration: #EC5C9C;");
});

test("theme lab page embeds the real App and exposes all controls", async () => {
  const html = await readFile(new URL("../theme-lab.html", import.meta.url), "utf8");
  const script = await readFile(new URL("../theme-lab.js", import.meta.url), "utf8");

  assert.match(html, /<iframe[^>]+data-role="app-preview"/);
  assert.equal((html.match(/data-theme-route=/g) ?? []).length, 5);
  assert.ok((html.match(/type="color"/g) ?? []).length >= 10);
  assert.match(html, /data-action="copy-theme"/);
  assert.match(html, /data-action="reset-theme"/);
  assert.match(html, /data-role="preview-status"/);
  assert.doesNotMatch(html, /preview-card/);
  assert.match(script, /contentDocument/);
  assert.match(script, /applyThemeValues/);
});
