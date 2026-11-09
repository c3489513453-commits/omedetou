export const DEVICE_PRESETS = Object.freeze([
  Object.freeze({ key: "adaptive", label: "自适应浏览器", width: null, height: null }),
  Object.freeze({ key: "iphone-se", label: "iPhone SE", width: 375, height: 667 }),
  Object.freeze({ key: "iphone-13", label: "iPhone 13 / 14", width: 390, height: 844 }),
  Object.freeze({ key: "iphone-max", label: "iPhone 14 Pro Max", width: 430, height: 932 })
]);

export function resolveDevice(key) {
  return DEVICE_PRESETS.find((device) => device.key === key) ?? DEVICE_PRESETS[0];
}

export function calculateAdaptiveSize({
  stageWidth,
  stageHeight,
  horizontalPadding,
  verticalPadding,
  maxWidth
}) {
  return {
    width: Math.min(maxWidth, Math.max(0, stageWidth - horizontalPadding)),
    height: Math.max(0, stageHeight - verticalPadding)
  };
}

export function calculatePreviewScale({
  viewportWidth,
  viewportHeight,
  deviceWidth,
  deviceHeight,
  chromeHeight,
  gutter
}) {
  const availableWidth = Math.max(0, viewportWidth - gutter);
  const availableHeight = Math.max(0, viewportHeight - chromeHeight - gutter);

  return Math.min(
    1,
    availableWidth / deviceWidth,
    availableHeight / deviceHeight
  );
}
