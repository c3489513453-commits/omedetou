import { buildPracticeDeck } from './meaning-practice-deck.js';
import { renderMeaningQuestion } from '../components/meaning-practice.js';
import { renderGrammarCard, renderGrammarPreview } from '../components/grammar-card.js';
import { renderCardStage } from '../components/page-shell.js';
import { renderConnectionPractice } from '../components/connection-practice.js';
import { renderTopBar } from '../components/top-bar.js';
import { bindMeaningCardNavigation } from './meaning-card-navigation.js';
import { renderPracticeComplete } from '../components/practice-complete.js';

export function mountComprehensive({ root, deck, connections, bookTitle, progress, preferences, bindCard, onPresent = () => {}, onAnswerFeedback = () => {}, onComplete = () => {}, pause = ms => new Promise(resolve => setTimeout(resolve, ms)), onExit, onError, active = () => true }) {
  // Reuse the formal meaning question builder; all textbook categories participate.
  const cards = deck.cards.filter(c => c.source.book_title === bookTitle);
  const questions = buildPracticeDeck(cards, '教材', { allLevels: true }).questions;
  const byUnit = new Map(questions.map(q => [q.id, q]));
  let state, busy = false;
  let cardUnit, detailsVisible = false;
  const history = [];
  let historyIndex = null;
  let connectionDetails = false;
  let completionAnnounced = false;
  function navigate(direction) {
    if (busy || !active()) return;
    if (direction > 0 && connectionDetails && historyIndex === null) {
      connectionDetails = false; paint({present:false}); return;
    }
    if (direction < 0) {
      const previous = (historyIndex ?? history.length) - 1;
      if (previous < 0) return;
      historyIndex = previous;
    } else if (historyIndex !== null) {
      historyIndex = historyIndex + 1 < history.length ? historyIndex + 1 : null;
    } else {
      if (state.task?.kind === 'card') void save(false);
      return;
    }
    detailsVisible = false;
    connectionDetails = false;
    paint();
  }
  function bindNavigation(kind) {
    const role = kind === 'meaning' ? 'meaning-swipe-card' : kind === 'connection' ? 'connection-swipe-card' : 'comprehensive-swipe-card';
    bindMeaningCardNavigation(root, navigate, {selector:`[data-role="${role}"]`});
  }
  const missingText = () => state.missing ? `另有 ${state.missing} 条语法等待接续题补齐，仍计入教材总量。` : '';
  const bind = () => {
    root.querySelectorAll('[data-action="exit"],[data-action="choose-level"]').forEach(b => b.addEventListener('click', onExit));
    bindCard();
  };
  function paint({ present = true } = {}) {
    if (!active()) return;
    const shown = historyIndex === null ? state : history[historyIndex];
    const task = shown.task;
    const question = task && byUnit.get(task.unit);
    if (!task) {
      root.innerHTML = renderPracticeComplete();
      bind();
      if (!completionAnnounced) { completionAnnounced = true; onComplete(); }
      return;
    }
    if (!task || !question) {
      root.innerHTML = `<main class="practice-shell practice-complete" data-role="comprehensive-swipe-card" tabindex="0"><section><h1>${state.finished ? '教材本轮完成' : '当前可学内容已完成'}</h1><p>${state.completed} / ${state.total}</p><p>${missingText()}</p>${task ? '<p>当前语法的含义选项不足，请补充教材内容。</p>' : ''}<button type="button" class="practice-primary" data-reload>继续学习</button><button type="button" data-action="exit">返回学习首页</button></section></main>`;
      root.querySelector('[data-reload]').textContent = state.finished ? '开始下一轮' : '继续学习';
      root.querySelector('[data-reload]').addEventListener('click', () => load(state.finished)); bind(); bindNavigation(); return;
    }
    if (task.kind === 'card') {
      if (cardUnit !== task.unit) { cardUnit = task.unit; detailsVisible = false; }
      root.innerHTML = `<main class="app-shell app-shell--card-browser comprehensive-card-shell">${renderTopBar({current:state.completed,total:state.total,label:`综合 Round ${state.round} 学习进度`,exitLabel:'退出练习'})}${renderCardStage(detailsVisible ? renderGrammarCard(question.card, preferences()) : renderGrammarPreview(question.card, preferences()), {neighbors:'next',swipe:true,swipeRole:'comprehensive-swipe-card'})}<footer class="app-brand">おめでどう</footer></main>`;
      const card = root.querySelector('[data-role="grammar-card"]');
      card?.setAttribute?.('tabindex', '0');
      card?.setAttribute?.('aria-label', `${question.card.content.grammar}，点击或按回车${detailsVisible ? '返回简览' : '查看详情'}`);
      const toggle = () => { if (!busy) { detailsVisible = !detailsVisible; paint({present:false}); } };
      card?.addEventListener('click', event => {
        if (!event.target.closest?.('button, a, input, label, [data-role="study-panel"]')) toggle();
      });
      card?.addEventListener('keydown', event => {
        if (event.target === card && ['Enter',' '].includes(event.key)) {
          event.preventDefault(); toggle(); root.querySelector('[data-role="grammar-card"]')?.focus?.({preventScroll:true});
        }
      });
    } else if (task.kind === 'meaning') {
      root.innerHTML = renderMeaningQuestion({ questions: [question], currentIndex: 0, completedQuestionIds: [], currentOptions: question.options }, preferences(), {current:state.completed,total:state.total,label:'综合含义学习进度'}, {neighbors:'next'});
      root.querySelectorAll('[data-option-id]').forEach(b => b.addEventListener('click', () => save(b.dataset.optionId === question.correctOptionId, b, b.dataset.optionId)));
    } else {
      const exercise = connections.exercises.find(e => e.id === state.connections[task.unit]);
      if (!exercise) { onError(new Error('接续题已改变，请重新加载')); return; }
      root.innerHTML = connectionDetails
        ? `<main class="app-shell app-shell--card-browser comprehensive-card-shell">${renderTopBar({current:state.completed,total:state.total,label:'综合接续学习进度',exitLabel:'退出练习'})}${renderCardStage(renderGrammarCard(question.card, preferences()), {neighbors:'next',swipe:true,swipeRole:'connection-swipe-card'})}<footer class="app-brand">おめでどう</footer></main>`
        : renderConnectionPractice({ exercise: { ...exercise, reviewCard: question.card }, current: state.completed + 1, total: state.total, selectedOptionId:historyIndex !== null ? shown.answer?.id ?? null : null, answeredCorrect:historyIndex !== null && shown.answer?.correct === true, preferences: preferences(), progress:{current:state.completed,total:state.total,label:'综合接续学习进度'}, stageOptions:{neighbors:'next'} });
      root.querySelector('[data-action="open-connection-detail"]')?.addEventListener('click', () => {
        if (!busy) { connectionDetails = true; paint({present:false}); }
      });
      root.querySelectorAll('[data-connection-option-id]').forEach(b => b.addEventListener('click', () => save(b.dataset.connectionOptionId === exercise.correctOptionId, b)));
      root.querySelector('[data-action="toggle-connection-translation"]')?.addEventListener('click', event => {
        const el = root.querySelector('#connection-translation'); el.hidden = !el.hidden;
        event.currentTarget.setAttribute('aria-expanded', String(!el.hidden));
        event.currentTarget.setAttribute('aria-label', `${el.hidden ? '显示' : '隐藏'}中文翻译`);
      });
    }
    if (historyIndex !== null) {
      root.querySelectorAll('[data-option-id], [data-connection-option-id]').forEach(button => {
        button.disabled = true;
        if ((button.dataset.optionId ?? button.dataset.connectionOptionId) === shown.answer?.id) {
          button.classList.add('is-selected', shown.answer.correct ? 'is-correct' : 'is-wrong');
        }
      });
    }
    bindNavigation(task.kind);
    bind();
    if (present) onPresent(question.card, task.kind);
  }
  async function save(correct, button = null, optionId = null) {
    if (busy || !active() || historyIndex !== null) return;
    busy = true;
    root.querySelectorAll('button').forEach(b => { b.disabled = true; });
    try {
      if (button) {
        button.classList.add('is-selected', correct ? 'is-correct' : 'is-wrong');
        const mark = button.querySelector?.('.practice-option__mark');
        if (mark) mark.textContent = correct ? '√' : '×';
        else button.insertAdjacentHTML?.('beforeend', `<span class="practice-option__mark" aria-hidden="true">${correct ? '√' : '×'}</span>`);
        onAnswerFeedback(correct);
        await pause(700);
        if (!active()) return;
      }
      const next = await progress.answerComprehensive({ book_title: bookTitle, version: state.version, unit: state.task.unit, kind: state.task.kind, correct });
      history.push({...state, answer:{id:optionId ?? button?.dataset.connectionOptionId,correct}});
      state = next;
      connectionDetails = false;
      paint();
    } catch (error) { fail(error); } finally { busy = false; }
  }
  function fail(error) {
    if (!active()) return;
    if (onError(error)) return;
    root.innerHTML = '<main class="practice-shell practice-status"><p role="alert">综合进度保存或加载失败。重新加载会恢复服务端进度。</p><button data-reload>重新加载</button><button data-action="exit">返回学习首页</button></main>';
    root.querySelector('[data-reload]').addEventListener('click', () => load()); bind();
  }
  async function load(restart = false) {
    try {
      state = await progress.startComprehensive(bookTitle, restart);
      if (!restart && state.finished) state = await progress.startComprehensive(bookTitle, true);
      history.length = 0; historyIndex = null; cardUnit = null; completionAnnounced = false; paint();
    } catch (error) { fail(error); }
  }
  return load();
}
