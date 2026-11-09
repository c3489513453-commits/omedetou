import { icon } from "./icons.js";
import { ACCOUNT_ROUTES } from '../lib/app-router.js';

const NAV = [
  ["rewards", "拼图奖励", "puzzle"],
  ["learning", "学习", "fireworks"],
  ["me", "我的", "user"]
];

const navigationIcon = name => name === 'fireworks'
  ? '<span class="bottom-nav__fireworks" aria-hidden="true" data-icon="fireworks"></span>'
  : icon(name);

export function renderAppShell(content, { route = "learning" } = {}) {
  if (ACCOUNT_ROUTES.includes(route)) return `<div class="app-shell app-shell--account app-shell--route-${route}"><main class="app-content app-content--account">${content}</main></div>`;
  const personal = ['me', 'profile', 'settings', 'security', 'clear-learning-data', 'delete-account', 'about', 'confirm-email-change'].includes(route);
  const active = route === "rewards" ? route : personal ? 'me' : "learning";
  return `<div class="app-shell app-shell--navigation app-shell--route-${route}"><main class="app-content app-content--${route}">${content}</main><nav class="bottom-nav" aria-label="App 主导航">${NAV.map(([name,label,iconName]) => `<button type="button" aria-label="${label}" data-route="${name}" ${active === name ? 'aria-current="page"' : ""}><span class="bottom-nav__icon">${navigationIcon(iconName)}</span><span class="bottom-nav__label" aria-hidden="true">${label}</span></button>`).join("")}</nav></div>`;
}
