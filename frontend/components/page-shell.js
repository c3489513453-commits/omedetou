import { renderGrammarCard, renderGrammarPreview } from "./grammar-card.js";
import { renderTopBar } from "./top-bar.js";

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

export function renderPageStatus(message, { busy = false, error = false, action = null } = {}) {
  const actionMarkup = action
    ? `<button type="button" data-action="${escapeHtml(action.name)}">${escapeHtml(action.label)}</button>`
    : "";
  return `<div class="page-status" aria-busy="${busy ? "true" : "false"}"><p role="${error ? "alert" : "status"}">${escapeHtml(message)}</p>${actionMarkup}</div>`;
}

export function renderPage(card, progress, preferences, { preview = true } = {}) {
  return `
    <div class="app-shell app-shell--card-browser">
      ${renderTopBar(progress)}
      ${renderCardStage(preview ? renderGrammarPreview(card, preferences) : renderGrammarCard(card, preferences), { neighbors: progress.total > 1 })}
      <footer class="app-brand">おめでどう</footer>
    </div>
  `;
}

export function renderCardStage(content, { neighbors = false, swipe = false, swipeRole = "meaning-swipe-card" } = {}) {
  return `<section class="card-stage" ${swipe ? `data-role="${escapeHtml(swipeRole)}" tabindex="0" aria-label="语法卡牌，可左右滑动回看已完成语法"` : ''} aria-live="polite" aria-atomic="true">
        <div class="card-stack" data-role="card-stack">
          ${neighbors && neighbors !== 'next' ? '<div class="card-neighbor card-neighbor--previous" aria-hidden="true"></div>' : ''}${neighbors ? '<div class="card-neighbor card-neighbor--next" aria-hidden="true"></div>' : ''}
          <div class="card-motion" data-role="card-motion">
            ${content}
          </div>
        </div>
      </section>`;
}
