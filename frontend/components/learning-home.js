import { VALID_LEVELS } from "../lib/learning-scope.js";
import { renderTextbookCover } from './textbook-cover.js';

const escapeHtml = value => String(value ?? "")
  .replaceAll("&", "&amp;").replaceAll("<", "&lt;").replaceAll(">", "&gt;")
  .replaceAll('"', "&quot;").replaceAll("'", "&#39;");

function renderActions(disabled, selectedAction) {
  const actions = [
    ["combined", "综合", "comprehensive"],
    ["cards", "卡片", "cards"],
    ["meaning", "含义", "meaning-practice"],
    ["connection", "接续", "connection-practice"]
  ];
  return `<div class="learning-actions" aria-label="学习功能"><div class="learning-actions__track">${actions.map(([kind, label, route]) => `
    <button type="button" class="learning-action learning-action--${kind}" data-learning-action="${route}" aria-pressed="${selectedAction === route}"${route && !disabled ? ` data-route="${route}"` : ""}${!route || disabled ? " disabled" : ""} aria-label="${!route ? `${label}练习尚未开放` : label}">
      <img class="learning-action__sheep" src="./assets/learning/paper-sheep.png" alt="" aria-hidden="true"><span class="learning-action__title">${label}</span>
    </button>`).join("")}</div></div>`;
}

function renderBook(book, selectedLevels) {
  const title = escapeHtml(book.title ?? book.display);
  const levels = new Set(book.levels ?? []);
  const selected = new Set(selectedLevels);
  const completed = Number(book.completed) || 0;
  const total = Number(book.total) || 0;
  const percent = total > 0 ? Math.max(0, Math.min(100, Math.round(completed / total * 100))) : 0;
  const round = escapeHtml(book.round ?? 1);
  const state = book.finished || (total > 0 && completed >= total) ? '本轮完成' : completed > 0 ? '进行中' : '待开始';
  return `<section class="learning-book-feature" aria-label="当前教材">
    <span class="learning-book-feature__status">${state} · 第 ${round} 轮</span>
    <div class="learning-book-feature__cover">${book.color || book.custom ? renderTextbookCover(book, true) : book.display === '蓝宝书' ? '<span class="learning-book-feature__cover-art"><img src="./assets/learning/lanbaoshu-cover.png" alt="蓝宝书封面" width="341" height="450"></span>' : renderTextbookCover(book, true)}</div>
    <div class="learning-book-feature__details">
      <div class="learning-book-feature__heading"><h2 title="${title}">${title}</h2><button type="button" data-action="switch-book" aria-label="修改教材与学习计划">修改 ›</button></div>
      <div class="learning-book-feature__summary"><span class="learning-book-feature__round">Round ${round}</span><span class="learning-book-feature__count">${completed} / ${total} 张</span></div>
      <div class="learning-book-feature__progress" role="progressbar" aria-label="综合学习进度" aria-valuemin="0" aria-valuemax="100" aria-valuenow="${percent}"><span style="width:${percent}%"></span></div>
      <div class="learning-book-feature__levels" role="group" aria-label="预选本书的等级语法">${VALID_LEVELS.map(level => `<button type="button" data-book-level="${level}" aria-pressed="${selected.has(level)}" aria-label="预选 ${level} 语法"${levels.has(level) ? "" : " disabled"}>${level}</button>`).join("")}</div>
    </div>
  </section>`;
}

export function renderBookPicker(books, current) {
  return `<div class="book-picker" data-book-picker><div class="book-picker__backdrop" data-action="close-book-picker"></div><section class="book-picker__sheet" role="dialog" aria-modal="true" aria-labelledby="book-picker-title"><div class="book-picker__heading"><h2 id="book-picker-title">选择教材</h2><button type="button" data-action="close-book-picker" aria-label="关闭教材选择">×</button></div><p>已发布教材 · 数量按语法卡去重</p><div class="book-picker__list">${books.map((book, index) => `<button type="button" data-select-book="${index}" aria-current="${book.display === current ? 'true' : 'false'}"><span>${escapeHtml(book.display)}</span><small>${book.total} 张卡${book.display === current ? ' · 当前教材' : ''}</small></button>`).join('')}</div></section></div>`;
}

export function renderLearningHome({ book = null, selectedLevels = [], selectedAction = null, status = "ready" } = {}) {
  const message = status === "loading" ? "正在加载教材…" : status === "error" ? "教材加载失败，请重试。" : "暂无可学习教材。";
  const content = book && status === "ready" ? renderBook(book, selectedLevels) : `<div class="learning-book-feature learning-book-feature--status"><p role="${status === "error" ? "alert" : "status"}">${message}</p>${status === "error" ? '<button type="button" data-action="retry-learning-books">重新加载</button>' : status === "empty" ? '<button type="button" data-action="switch-book">查看书架与定制教材</button>' : ""}</div>`;
  return `<section class="learning-home"><h1 class="sr-only">学习</h1><div class="learning-home__hero" aria-hidden="true"></div>${content}${renderActions(!book || status !== "ready", selectedAction)}</section>`;
}
