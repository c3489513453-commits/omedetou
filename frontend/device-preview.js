import {
  DEVICE_PRESETS,
  calculateAdaptiveSize,
  calculatePreviewScale,
  resolveDevice
} from "./lib/device-preview.js";

const STORAGE_KEY = "omedetou.previewDevice";
const select = document.querySelector("#device-select");
const dimensions = document.querySelector("#device-dimensions");
const toolbar = document.querySelector("#preview-toolbar");
const stage = document.querySelector("#device-stage");
const viewport = document.querySelector("#device-viewport");
const phone = document.querySelector("#device-phone");

for (const device of DEVICE_PRESETS) {
  const option = document.createElement("option");
  option.value = device.key;
  option.textContent = device.width
    ? `${device.label} · ${device.width} × ${device.height}`
    : device.label;
  select.append(option);
}

let storedKey = "adaptive";
try {
  storedKey = localStorage.getItem(STORAGE_KEY) ?? storedKey;
} catch {
  storedKey = "adaptive";
}

select.value = resolveDevice(storedKey).key;

function applyPreviewLayout() {
  const device = resolveDevice(select.value);

  if (device.width === null || device.height === null) {
    const stageStyle = getComputedStyle(stage);
    const { width, height } = calculateAdaptiveSize({
      stageWidth: stage.clientWidth,
      stageHeight: stage.clientHeight,
      horizontalPadding: parseFloat(stageStyle.paddingLeft) + parseFloat(stageStyle.paddingRight),
      verticalPadding: parseFloat(stageStyle.paddingTop) + parseFloat(stageStyle.paddingBottom),
      maxWidth: 430
    });
    viewport.style.width = `${width}px`;
    viewport.style.height = `${height}px`;
    phone.style.width = "100%";
    phone.style.height = "100%";
    phone.style.transform = "none";
    dimensions.value = `${Math.round(width)} × ${Math.round(height)} · 自适应`;
    document.documentElement.dataset.previewMode = "adaptive";
    return;
  }

  const scale = calculatePreviewScale({
    viewportWidth: window.innerWidth,
    viewportHeight: window.innerHeight,
    deviceWidth: device.width,
    deviceHeight: device.height,
    chromeHeight: toolbar.getBoundingClientRect().height,
    gutter: 32
  });

  viewport.style.width = `${device.width * scale}px`;
  viewport.style.height = `${device.height * scale}px`;
  phone.style.width = `${device.width}px`;
  phone.style.height = `${device.height}px`;
  phone.style.transform = `scale(${scale})`;
  dimensions.value = `${device.width} × ${device.height}${scale < 1 ? ` · ${Math.round(scale * 100)}%` : ""}`;
  document.documentElement.dataset.previewMode = "fixed";
}

select.addEventListener("change", () => {
  try {
    localStorage.setItem(STORAGE_KEY, resolveDevice(select.value).key);
  } catch {
    // Preview still works when storage is unavailable.
  }
  applyPreviewLayout();
});

let resizeFrame = 0;
window.addEventListener("resize", () => {
  cancelAnimationFrame(resizeFrame);
  resizeFrame = requestAnimationFrame(applyPreviewLayout);
});

applyPreviewLayout();
