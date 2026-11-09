import { renderCardStage } from './page-shell.js';
import { icon } from "./icons.js";
import { renderTopBar } from './top-bar.js';
import { audioAttributes } from "./grammar-card.js";
import { renderPracticeComplete } from './practice-complete.js';

const escapeHtml = value => String(value)
  .replaceAll("&", "&amp;")
  .replaceAll("<", "&lt;")
  .replaceAll(">", "&gt;")
  .replaceAll('"', "&quot;")
  .replaceAll("'", "&#039;");

function renderSentencePart(exercise, text, offset) {
  const ranges = [...(exercise.grammarHighlights ?? [])].sort((a, b) => a.start - b.start);
  let cursor = 0;
  let html = "";
  for (const range of ranges) {
    const start = range.start - offset, end = range.end - offset;
    if (!Number.isInteger(start) || !Number.isInteger(end) || start < cursor || end <= start || end > text.length || text.slice(start, end) !== range.surface) continue;
    html += escapeHtml(text.slice(cursor, start));
    html += `<mark class="connection-grammar-highlight">${escapeHtml(text.slice(start, end))}</mark>`;
    cursor = end;
  }
  return html + escapeHtml(text.slice(cursor));
}

export function renderConnectionPractice({ exercise, previousExercise = null, current, total, selectedOptionId = null, answeredCorrect = false, translationVisible = false, saving = false, saveError = null, preferences = null, progress = null, stageOptions = {} }) {
  const answeredWrong = selectedOptionId !== null && !answeredCorrect;
  const answer = exercise.options.find(option => option.id === exercise.correctOptionId)?.text ?? "";
  const afterOffset = exercise.sentenceBefore.length + answer.length;
  const selectedAnswer = exercise.options.find(option => option.id === selectedOptionId)?.text;
  const blankState = selectedAnswer ? answeredCorrect ? " is-correct" : " is-wrong" : "";
  const blankWidth = Math.max(2, ...exercise.options.map(option => [...option.text].length));
  return `<main class="app-shell app-shell--card-browser connection-card-shell">
    ${renderTopBar({ current: current - 1, total, label: '接续练习进度', ...progress, exitLabel: '退出练习',
      rightAction: 'review-previous-connection', rightLabel: previousExercise ? `回顾上一题：${previousExercise.grammar}` : '回顾已完成语法',
      rightDisabled: !previousExercise || answeredCorrect || saving || !previousExercise.reviewCard })}
    ${renderCardStage(`<article class="grammar-card connection-practice-card connection-question-card">
      <div class="connection-question-content">
      <h1 lang="ja">${renderSentencePart(exercise, exercise.sentenceBefore, 0)}<span class="connection-practice-blank${blankState}" style="--connection-blank-width:${blankWidth}em">${selectedAnswer ? escapeHtml(selectedAnswer) : "　"}</span>${renderSentencePart(exercise, exercise.sentenceAfter, afterOffset)}</h1>
      <div class="connection-grammar-summary">
      <button type="button" class="connection-summary-open" data-action="open-connection-detail" aria-label="查看${escapeHtml(exercise.grammar)}的语法详情"${exercise.reviewCard ? '' : ' disabled'}>
        <span class="connection-grammar-title"><span class="practice-eyebrow" lang="ja">${escapeHtml(exercise.grammar)}</span></span>
        ${exercise.meaning ? `<span class="connection-practice-meaning">${escapeHtml(exercise.meaning)}</span>` : ''}
      </button>
      <button class="grammar-audio-button" type="button" data-role="grammar-audio" ${audioAttributes(exercise.reviewCard?.audio?.title?.url, '播放语法读音', '暂无可用语法音频', preferences)} data-audio-key="${escapeHtml(`${exercise.reviewCard?.id ?? exercise.cardId}:title`)}">${icon("volume")}</button>
      </div>
      ${exercise.translation ? `<div class="connection-practice-translation"><button type="button" class="connection-translation-toggle" data-action="toggle-connection-translation" aria-expanded="${translationVisible}" aria-controls="connection-translation" aria-label="${translationVisible ? "隐藏" : "显示"}中文翻译">译</button><span id="connection-translation"${translationVisible ? "" : " hidden"}>${escapeHtml(exercise.translation)}</span></div>` : ""}
      <div class="connection-practice-hint${answeredWrong || answeredCorrect ? '' : ' is-hidden'}" aria-live="polite" aria-hidden="${!(answeredWrong || answeredCorrect)}"><span>接续提示</span><strong>${escapeHtml(exercise.connection)}</strong></div>
      </div>
      <div class="connection-question-card__answers"><div class="practice-options">
        ${exercise.options.map(option => {
          const chosen = option.id === selectedOptionId;
          const state = chosen ? answeredCorrect ? " is-selected is-correct" : " is-selected is-wrong" : "";
          const mark = `<span class="practice-option__mark" aria-hidden="true">${chosen ? answeredCorrect ? "√" : "×" : ''}</span>`;
          return `<button type="button" class="practice-option${state}" data-connection-option-id="${escapeHtml(option.id)}"${answeredCorrect ? " disabled" : ""}><span>${escapeHtml(option.text)}</span>${mark}</button>`;
        }).join("")}
      </div></div>
    </article>`, { neighbors: total > 1, swipe: true, swipeRole: "connection-swipe-card", ...stageOptions })}
    <footer class="connection-card-footer">${saveError ? `<p role="alert">练习进度保存失败，请重试。</p>` : ""}
    ${saveError && !answeredCorrect ? '<button type="button" class="practice-primary" data-action="retry-connection-wrong">错题记录保存失败，重试</button>' : ""}
    ${answeredCorrect && (saveError || saving) ? `<button type="button" class="practice-primary" data-action="next-connection"${saving ? " disabled" : ""}>${saving ? "正在保存…" : "重试保存"}</button>` : ""}
    <span class="app-brand">おめでどう</span></footer>
  </main>`;
}

export function renderConnectionComplete() {
  return renderPracticeComplete();
}

// Keep the stage/card and its entrance animation intact while answering one question.
export function updateConnectionFeedback(root, { exercise, selectedOptionId, answeredCorrect, saving = false }) {
  const blank = root.querySelector('.connection-practice-blank');
  const hint = root.querySelector('.connection-practice-hint');
  const buttons = [...root.querySelectorAll('[data-connection-option-id]')];
  if (!blank?.classList || !hint?.classList || !buttons.length || buttons.some(button => !button.querySelector('.practice-option__mark'))) return false;
  const answered = selectedOptionId != null;
  blank.textContent = exercise.options.find(option => option.id === selectedOptionId)?.text ?? '　';
  blank.classList.toggle('is-correct', answered && answeredCorrect);
  blank.classList.toggle('is-wrong', answered && !answeredCorrect);
  hint.classList.toggle('is-hidden', !answered);
  hint.setAttribute('aria-hidden', String(!answered));
  for (const button of buttons) {
    const chosen = button.dataset.connectionOptionId === selectedOptionId;
    button.classList.toggle('is-selected', chosen);
    button.classList.toggle('is-correct', chosen && answeredCorrect);
    button.classList.toggle('is-wrong', chosen && !answeredCorrect);
    button.querySelector('.practice-option__mark').textContent = chosen ? answeredCorrect ? '√' : '×' : '';
    button.disabled = answeredCorrect || saving;
  }
  const previous = root.querySelector("[data-action='review-previous-connection']");
  if (previous && (answeredCorrect || saving)) previous.disabled = true;
  const footer = root.querySelector('.connection-card-footer');
  if (footer) footer.innerHTML = `${answeredCorrect && saving ? '<button type="button" class="practice-primary" disabled>正在保存…</button>' : ''}<span class="app-brand">おめでどう</span>`;
  return true;
}
