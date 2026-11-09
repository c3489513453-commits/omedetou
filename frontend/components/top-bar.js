import { icon } from "./icons.js";
import { renderLearningProgress } from './learning-progress.js';

const escape = value => String(value).replaceAll('&', '&amp;').replaceAll('"', '&quot;').replaceAll('<', '&lt;').replaceAll('>', '&gt;');

export function renderTopBar({ current, total, label = '卡片浏览进度', exitAction = 'exit', exitLabel = '退出卡片学习', rightAction = 'categories', rightLabel = '卡片分类暂不可用', rightDisabled = true }) {
  return `
    <header class="top-bar" data-role="top-bar">
      <button class="icon-button" type="button" aria-label="${escape(exitLabel)}" data-action="${escape(exitAction)}">
        ${icon("exit")}
      </button>
      <div class="top-bar__title-group">
        ${renderLearningProgress({ current, total, label })}
      </div>
      <button class="icon-button" type="button" aria-label="${escape(rightLabel)}" data-action="${escape(rightAction)}"${rightDisabled ? " disabled" : ""}>
        ${icon("layers")}
      </button>
    </header>
  `;
}
