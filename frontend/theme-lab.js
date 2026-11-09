import {
  THEME_ROUTES,
  THEME_TOKENS,
  applyThemeValues,
  formatThemeParameters,
  normalizeThemeValues,
} from "./lib/theme-lab.js";

const controls = [...document.querySelectorAll("input[data-token]")];
const routeButtons = [...document.querySelectorAll("[data-theme-route]")];
const previewFrame = document.querySelector("[data-role='app-preview']");
const status = document.querySelector("[data-role='preview-status']");
const parameters = document.querySelector("[data-role='theme-parameters']");
const resetButton = document.querySelector("[data-action='reset-theme']");
const copyButton = document.querySelector("[data-action='copy-theme']");

const themeStyle = getComputedStyle(document.documentElement);
controls.forEach(control => {
  const value = themeStyle.getPropertyValue(control.dataset.token).trim();
  if (/^#[0-9a-f]{6}$/i.test(value)) control.value = value;
});
const defaults = Object.freeze(Object.fromEntries(controls.map(control => [control.dataset.token, control.value.toUpperCase()])));
let currentValues = { ...defaults };

function setStatus(message, state = "ready") {
  status.textContent = message;
  status.dataset.state = state;
}

function readControls() {
  return normalizeThemeValues(Object.fromEntries(controls.map(control => [control.dataset.token, control.value])), THEME_TOKENS);
}

function applyToPreview() {
  try {
    const previewRoot = previewFrame.contentDocument?.documentElement;
    if (!previewRoot) {
      setStatus("真实前端尚未载入，请稍候。", "loading");
      return false;
    }
    applyThemeValues(previewRoot.style, currentValues);
    setStatus("正在预览真实前端 · 颜色仅临时生效");
    return true;
  } catch {
    setStatus("无法访问真实前端，请确认本地服务从同一地址打开。", "error");
    return false;
  }
}

function renderTheme() {
  currentValues = readControls();
  parameters.textContent = formatThemeParameters(currentValues);
  applyToPreview();
}

function selectRoute(routeId) {
  const route = THEME_ROUTES.find(item => item.id === routeId);
  if (!route) return;
  routeButtons.forEach(button => button.setAttribute("aria-pressed", String(button.dataset.themeRoute === routeId)));
  try {
    previewFrame.contentWindow.location.hash = route.hash;
    setStatus(`正在切换到${route.label}…`, "loading");
    window.setTimeout(applyToPreview, 0);
  } catch {
    setStatus("页面切换失败，请重新载入配色实验室。", "error");
  }
}

controls.forEach(control => control.addEventListener("input", renderTheme));
routeButtons.forEach(button => button.addEventListener("click", () => selectRoute(button.dataset.themeRoute)));
previewFrame.addEventListener("load", applyToPreview);

resetButton.addEventListener("click", () => {
  controls.forEach(control => { control.value = defaults[control.dataset.token]; });
  renderTheme();
  setStatus("已恢复正式主题默认颜色");
});

copyButton.addEventListener("click", async () => {
  try {
    await navigator.clipboard.writeText(formatThemeParameters(currentValues));
    setStatus("颜色参数已复制");
  } catch {
    setStatus("浏览器未允许自动复制，请手动复制下方参数。", "error");
  }
});

renderTheme();
