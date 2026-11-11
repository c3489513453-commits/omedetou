import { audioAttributes, renderGrammarCard } from "./grammar-card.js";
import { icon } from "./icons.js";
import { renderTopBar } from './top-bar.js';
import { renderCardStage } from './page-shell.js';
import { renderPracticeComplete } from './practice-complete.js';

const escapeHtml = (value) => String(value)
  .replaceAll("&", "&amp;")
  .replaceAll("<", "&lt;")
  .replaceAll(">", "&gt;")
  .replaceAll('"', "&quot;")
  .replaceAll("'", "&#039;");

function currentQuestion(session) {
  return session.questions[session.currentIndex];
}

function previousQuestion(session) {
  const questionId = session.completedQuestionIds.at(-1);
  return session.questions.find((question) => question.id === questionId) ?? session.historyQuestions?.at(-1) ?? null;
}

function renderPracticeTopline(session, progress, exitAction = 'choose-level') {
  return renderTopBar({ current: session.completedQuestionIds.length, total: session.questions.length,
    label: '含义练习进度', ...progress, exitAction, exitLabel: exitAction === 'choose-level' ? '退出练习' : '返回当前题',
    rightAction: 'review-previous', rightLabel: '回顾已完成语法', rightDisabled: !previousQuestion(session) });
}

export function renderLevelSelection(levels) {
  return `
    <main class="practice-shell practice-selection">
      <header class="practice-header">
        <p class="practice-eyebrow">语法含义练习</p>
        <h1>选择练习等级</h1>
        <p>根据语法标题，从四个含义中选出正确答案。</p>
      </header>
      <div class="practice-levels" aria-label="JLPT 等级">
        ${levels.map((level) => `<button class="practice-level" type="button" data-level="${escapeHtml(level)}">${escapeHtml(level)}</button>`).join("")}
      </div>
      <footer class="app-brand">おめでどう</footer>
    </main>`;
}

export function renderMeaningQuestion(session, preferences, progress = null, stageOptions = {}) {
  const { readOnly = session.phase === 'review', ...stage } = stageOptions;
  const question = currentQuestion(session);
  const example = question.card?.content?.usages?.[0]?.example?.ja;
  return `
    <main class="app-shell app-shell--card-browser meaning-practice-shell">
      ${renderPracticeTopline(session, progress)}
      ${renderCardStage(`<article class="grammar-card meaning-question-card" aria-labelledby="practice-grammar">
        <div class="meaning-question-card__prompt">
        <div class="practice-prompt">
          <h1 id="practice-grammar">${escapeHtml(question.grammar)}</h1>
          ${question.reading ? `<div class="practice-reading-row">${preferences?.show_reading === false ? '' : `<p class="practice-reading">${escapeHtml(question.reading)}</p>`}<button type="button" class="practice-audio-button" ${audioAttributes(question.card?.audio?.title?.url, '播放语法读音', '暂无可用语法音频', preferences)} data-role="practice-reading-audio" data-audio-key="${escapeHtml(`${question.card?.id}:title`)}">${icon("volume")}</button></div>` : ""}
        </div>
        <div class="practice-hint-slot" aria-live="polite">
          ${session.hadWrongAnswer && example ? `<p class="practice-example-hint"><span>例：</span>${escapeHtml(example)}</p>` : ""}
        </div>
        </div><div class="meaning-question-card__answers"><div class="practice-options">
          ${session.currentOptions.map((option) => {
            const selected = option.id === session.selectedOptionId;
            const correct = selected && session.feedback === "correct";
            const wrong = selected && session.feedback === "wrong";
            const stateClasses = selected ? ` is-selected ${correct ? "is-correct" : wrong ? "is-wrong" : ""}` : "";
            const mark = correct ? "√" : wrong ? "×" : "";
            return `<button type="button" data-option-id="${escapeHtml(option.id)}" ${readOnly ? 'disabled' : ''} class="practice-option${stateClasses}"><span class="meaning-option-circle" aria-hidden="true"></span><span class="meaning-option-text" title="${escapeHtml(option.text)}">${escapeHtml(option.text)}</span>${mark ? `<span class="practice-option__mark" aria-hidden="true">${mark}</span>` : ""}</button>`;
          }).join("")}
        </div></div>
      </article>`, { neighbors: session.questions.length > 1 || !!session.historyQuestions?.length, swipe: true, ...stage })}
      <footer class="app-brand">おめでどう</footer>
    </main>`;
}

export function renderMeaningHistoryReview(session, question, preferences, { questionOnly = false, usageIndex = 0 } = {}) {
  if (questionOnly) return renderMeaningQuestion({ ...session, questions: [question], currentIndex: 0, currentOptions: question.options,
    selectedOptionId: question.correctOptionId, feedback: 'correct', hadWrongAnswer: question.answerHadWrong ?? false }, preferences,
    { total: session.questions.length }, { readOnly: true, neighbors: true });
  return `
    <main class="app-shell app-shell--card-browser meaning-practice-shell meaning-practice-shell--review">
      ${renderPracticeTopline(session, null, "choose-level")}
      ${renderCardStage(renderMeaningUsageCard(question, preferences, usageIndex), { neighbors: session.questions.length > 1 || !!session.historyQuestions?.length, swipe: true })}
      <footer class="app-brand">おめでどう</footer>
    </main>`;
}

export function renderMeaningReview(session, preferences, usageIndex = 0) {
  const question = currentQuestion(session);
  return `
    <main class="app-shell app-shell--card-browser meaning-practice-shell meaning-practice-shell--review">
      ${renderPracticeTopline(session, null, "choose-level")}
      ${renderCardStage(renderMeaningUsageCard(question, preferences, usageIndex), { neighbors: session.questions.length > 1 || !!session.historyQuestions?.length, swipe: true })}
      <footer class="app-brand">おめでどう</footer>
    </main>`;
}

export function renderMeaningComplete(session, { returnLabel = "返回首页" } = {}) {
  return renderPracticeComplete({ exitAction: 'choose-level', returnLabel });
}

export function renderPracticeStatus(message, { busy = false, error = false, retry = false, returnLabel = "返回等级选择" } = {}) {
  return `
    <main class="practice-shell practice-status" aria-busy="${busy ? "true" : "false"}">
      <p role="${error ? "alert" : "status"}">${escapeHtml(message)}</p>
      ${retry ? '<button type="button" class="practice-primary" data-action="retry">重试</button>' : ""}
      <button type="button" class="practice-link" data-action="choose-level">${escapeHtml(returnLabel)}</button>
    </main>`;
}


export function renderMeaningUsageCard(question,preferences,usageIndex=0){
 const cards=question.usageCards?.length?question.usageCards:[question.card];
 const index=Math.min(Math.max(Number(usageIndex)||0,0),cards.length-1);
 return renderGrammarCard(cards[index],preferences,{usageCount:cards.length,usageIndex:index});
}
