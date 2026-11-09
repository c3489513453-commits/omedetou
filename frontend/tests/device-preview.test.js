import test from "node:test";
import assert from "node:assert/strict";

import {
  DEVICE_PRESETS,
  calculateAdaptiveSize,
  calculatePreviewScale,
  resolveDevice
} from "../lib/device-preview.js";

test("device presets expose the approved adaptive and iPhone viewports", () => {
  assert.deepEqual(DEVICE_PRESETS, [
    { key: "adaptive", label: "自适应浏览器", width: null, height: null },
    { key: "iphone-se", label: "iPhone SE", width: 375, height: 667 },
    { key: "iphone-13", label: "iPhone 13 / 14", width: 390, height: 844 },
    { key: "iphone-max", label: "iPhone 14 Pro Max", width: 430, height: 932 }
  ]);
});

test("unknown device selection falls back to adaptive preview", () => {
  assert.deepEqual(resolveDevice("missing-device"), DEVICE_PRESETS[0]);
  assert.deepEqual(resolveDevice("iphone-13"), DEVICE_PRESETS[2]);
});

test("fixed device scales down to remain fully visible in a short viewport", () => {
  const scale = calculatePreviewScale({
    viewportWidth: 800,
    viewportHeight: 700,
    deviceWidth: 390,
    deviceHeight: 844,
    chromeHeight: 100,
    gutter: 32
  });

  assert.equal(scale, 568 / 844);
});

test("fixed device never enlarges beyond its logical CSS size", () => {
  assert.equal(calculatePreviewScale({
    viewportWidth: 1600,
    viewportHeight: 1200,
    deviceWidth: 390,
    deviceHeight: 844,
    chromeHeight: 80,
    gutter: 24
  }), 1);
});

test("preview scale stays non-negative when desktop space collapses", () => {
  assert.equal(calculatePreviewScale({
    viewportWidth: 10,
    viewportHeight: 10,
    deviceWidth: 390,
    deviceHeight: 844,
    chromeHeight: 80,
    gutter: 24
  }), 0);
});

test("adaptive preview uses the stage content box instead of overflowing its padding", () => {
  assert.deepEqual(calculateAdaptiveSize({
    stageWidth: 1280,
    stageHeight: 644,
    horizontalPadding: 32,
    verticalPadding: 32,
    maxWidth: 430
  }), { width: 430, height: 612 });
});

test("adaptive preview remains non-negative when padding consumes the stage", () => {
  assert.deepEqual(calculateAdaptiveSize({
    stageWidth: 20,
    stageHeight: 20,
    horizontalPadding: 32,
    verticalPadding: 32,
    maxWidth: 430
  }), { width: 0, height: 0 });
});
