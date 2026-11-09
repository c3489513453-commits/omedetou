export const THEME_ROUTES = Object.freeze([
  Object.freeze({ id: "learning", label: "学习首页", hash: "#/learning" }),
  Object.freeze({ id: "cards", label: "知识卡片", hash: "#/learning/cards" }),
  Object.freeze({ id: "meaning-practice", label: "含义练习", hash: "#/learning/meaning-practice" }),
  Object.freeze({ id: "connection-practice", label: "接续练习", hash: "#/learning/connection-practice" }),
  Object.freeze({ id: "comprehensive", label: "综合练习", hash: "#/learning/comprehensive" }),
]);

export const THEME_TOKENS = Object.freeze([
  "--color-background-paper",
  "--color-background-deep",
  "--color-surface-card",
  "--color-surface-soft",
  "--color-ink-primary",
  "--color-ink-secondary",
  "--color-ink-muted",
  "--color-accent-celebration",
  "--color-accent-deep",
  "--color-accent-soft",
  "--color-review-warning",
]);

export function normalizeThemeValues(values = {}, allowedTokens = THEME_TOKENS) {
  const allowed = new Set(allowedTokens);
  return Object.fromEntries(Object.entries(values).flatMap(([token, value]) => {
    const normalized = String(value ?? "").toUpperCase();
    return allowed.has(token) && /^#[0-9A-F]{6}$/.test(normalized) ? [[token, normalized]] : [];
  }));
}

export function applyThemeValues(style, values = {}) {
  Object.entries(values).forEach(([token, value]) => style.setProperty(token, value));
}

export function formatThemeParameters(values = {}) {
  return Object.entries(values).map(([token, value]) => `${token}: ${value};`).join("\n");
}
