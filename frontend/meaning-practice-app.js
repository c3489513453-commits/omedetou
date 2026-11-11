import { bindMeaningCardNavigation } from './lib/meaning-card-navigation.js';
import { createCardFavorites } from './lib/card-favorites.js';
import { createGrammarLibraryApi } from './data/grammar-library.js';
import {
  renderLevelSelection,
  renderMeaningComplete,
  renderMeaningHistoryReview,
  renderMeaningQuestion,
  renderMeaningReview,
  renderPracticeStatus
} from "./components/meaning-practice.js";
import { loadLearningCards } from "./data/learning-cards.js";
import { createPracticeProgressClient } from "./data/practice-progress.js";
import { buildPracticeDeck } from "./lib/meaning-practice-deck.js";
import { filterAuxiliaryDeck } from './lib/learning-books.js';
import {
  answerCurrentQuestion,
  createPracticeSession,
  restartPracticeSession,
  resumeCurrentQuestion
} from "./lib/meaning-practice-session.js";

const LEVELS = Object.freeze(["N1", "N2", "N3", "N4", "N5"]);

export function createMeaningPracticeController({ loadCards = loadLearningCards, practiceProgress = null, random = Math.random, onChange = () => {}, schedule = (commit) => commit(), initialLevel = null, learningScope = null, resolveLearningScope = null, deferWrongAnswers = false } = {}) {
  const embedded = initialLevel !== null || learningScope !== null;
  let sharedLevel = learningScope ? `${learningScope.bookTitle} · ${learningScope.levels.join('、') || '全部等级'}` : LEVELS.includes(initialLevel) ? initialLevel : "N3";
  let cards = null;
  let deck = null;
  let session = null;
  let answering = false;
  let backendSessionId = null;
  let pendingWrong = null;
  let checkpointSaving = false;
  const wrongQuestionIds = new Set();
  let answeredHistory = [];
  let view = Object.freeze({ kind: "loading" });

  const publish = (next) => {
    view = Object.freeze(next);
    onChange(view);
  };

  const publishSession = () => publish({ kind: session.phase, session });

  async function loadLevel(level) {
    if (!cards) return;
    if (!practiceProgress) wrongQuestionIds.clear();
    let completedHistory = [];
    const levelCards = learningScope ? filterAuxiliaryDeck({ cards }, learningScope.bookTitle, learningScope.levels).cards : cards.filter((card) => card?.source?.level === level);
    if (!levelCards.length) {
      publish({ kind: "empty", reason: "empty-level", level });
      return;
    }
    deck = learningScope
      ? buildPracticeDeck(filterAuxiliaryDeck({ cards }, learningScope.bookTitle, []).cards, level, { random, allLevels: true, questionCards: levelCards })
      : buildPracticeDeck(cards, level, { random });
    if (!deck.questions.length) {
      publish({ kind: "empty", reason: "insufficient-content", level, skipped: deck.skipped });
      return;
    }
    if (practiceProgress) {
      const remote = learningScope
        ? await practiceProgress.start('meaning', learningScope.levels.length === 1 ? learningScope.levels[0] : 'ALL', deck.questions.map(question => question.id), learningScope)
        : await practiceProgress.start("meaning", level, deck.questions.map(question => question.id));
      if (remote.id !== backendSessionId) wrongQuestionIds.clear();
      backendSessionId = remote.id;
      for (const item of remote.items) if (item.first_wrong_at) wrongQuestionIds.add(item.question_id);
      const pendingIds = remote.items.filter(item => item.status === "pending").sort((a, b) => a.position - b.position).map(item => item.question_id);
      const byId = new Map(deck.questions.map(question => [question.id, question]));
      completedHistory = remote.items.filter(item => item.status === "completed").sort((a, b) => a.position - b.position).map(item => byId.get(item.question_id)).filter(Boolean);
      deck = Object.freeze({ ...deck, questions: Object.freeze(pendingIds.map(id => byId.get(id)).filter(Boolean)) });
      if (!deck.questions.length) {
        const complete = await practiceProgress.completeSession(backendSessionId);
        session = Object.freeze({ level, questions: Object.freeze([]), completedQuestionIds: Object.freeze([]), phase: "complete", reward: complete.reward });
        publishSession(); return;
      }
    }
    answeredHistory = [...completedHistory];
    session = Object.freeze({ ...createPracticeSession(deck), historyQuestions: Object.freeze(completedHistory) });
    publishSession();
  }

  async function selectLevel(level) {
    try { await loadLevel(level); }
    catch (error) { publish({ kind: "error", error }); }
  }

  async function start() {
    publish({ kind: "loading" });
    try {
      if (pendingWrong) {
        await practiceProgress.recordWrong(pendingWrong.sessionId, pendingWrong.questionId);
        pendingWrong = null;
      }
      const documentData = await loadCards();
      learningScope = resolveLearningScope?.(documentData) ?? learningScope;
      if (learningScope) sharedLevel = `${learningScope.bookTitle} · ${learningScope.levels.join('、') || '全部等级'}`;
      cards = documentData.cards;
      if (embedded) await selectLevel(sharedLevel);
      else publish({ kind: "level-selection", levels: LEVELS });
    } catch (error) {
      publish({ kind: "error", error });
    }
  }

  function resumeDeferred() {
    if (!session || answering || checkpointSaving || pendingWrong || session.phase !== 'review') return;
    const question = session.questions[session.currentIndex];
    // A corrected answer is complete after its detail has been reviewed.
    // Preserve the first-wrong outcome, but never requeue it behind the next task.
    session = answerCurrentQuestion({ ...session, phase:'question', attemptCount:0, hadWrongAnswer:false }, question.correctOptionId);
    if (practiceProgress && backendSessionId) {
      answering = true;
      void practiceProgress.completeQuestion(backendSessionId, question.id, !wrongQuestionIds.has(question.id)).then(async () => {
        if (session.phase === 'complete') {
          const result = await practiceProgress.completeSession(backendSessionId);
          session = Object.freeze({ ...session, reward:result.reward });
        }
        publishSession();
      }).catch(error => publish({kind:'error',error})).finally(() => { answering=false; });
    } else publishSession();
  }

  function browseHistory(direction) {
    if (deferWrongAnswers && session?.phase === 'review' && view.kind !== 'history-review' && direction > 0) { resumeDeferred(); return; }
    if (!session || answering || pendingWrong || checkpointSaving || !['question', 'review', 'history-review'].includes(view.kind)) return;
    const history = deferWrongAnswers ? answeredHistory.filter(q => session.phase !== 'review' || q !== answeredHistory.at(-1)) : [...(session.historyQuestions ?? []), ...session.completedQuestionIds.map(id => session.questions.find(q => q.id === id)).filter(Boolean)];
    const index = view.kind === 'history-review' ? history.indexOf(view.question) : history.length;
    const next = index + (direction < 0 ? -1 : 1);
    if (next < 0 || next > history.length) return;
    if (next === history.length) publishSession();
    else publish({ kind: 'history-review', session, question: history[next], questionOnly: deferWrongAnswers });
  }

  return {
    get view() { return view; },
    selectUsage(index) {
      if(answering||!['review','history-review'].includes(view.kind))return;
      const question=view.question??session?.questions?.[session.currentIndex];
      if(!Number.isInteger(index)||index<0||index>=(question?.usageCards?.length??1))return;
      publish({...view,usageIndex:index});
    },
    start,
    retry: start,
    selectLevel,
    answer(optionId, duringSelection) {
      if (!session || answering || pendingWrong || (deferWrongAnswers && (view.kind !== 'question' || session.phase !== 'question'))) return;
      answering = true;
      const question = session.questions[session.currentIndex];
      const isCorrect = optionId === question.correctOptionId;
      if (!isCorrect && session.currentOptions.some(option => option.id === optionId)) wrongQuestionIds.add(question.id);
      try {
        duringSelection?.();
        if (isCorrect) {
          publish({
            kind: "question",
            session: Object.freeze({ ...session, selectedOptionId: optionId, feedback: "correct" })
          });
          schedule(() => {
            if (deferWrongAnswers) answeredHistory.push(Object.freeze({ ...question, answerHadWrong: session.hadWrongAnswer }));
            session = deferWrongAnswers && session.hadWrongAnswer
              ? Object.freeze({ ...session, phase:'review', selectedOptionId:optionId, feedback:'correct_review_required' })
              : answerCurrentQuestion(session, optionId);
            answering = false;
            if (practiceProgress && backendSessionId && session.completedQuestionIds.includes(question.id)) {
              answering = true;
              void practiceProgress.completeQuestion(backendSessionId, question.id, !wrongQuestionIds.has(question.id)).then(async () => {
                if (session.phase === "complete") {
                  const complete = await practiceProgress.completeSession(backendSessionId);
                  session = Object.freeze({ ...session, reward: complete.reward });
                }
                publishSession();
              }).catch(error => publish({ kind: "error", error })).finally(() => { answering = false; });
            } else publishSession();
          });
          return;
        }
        session = deferWrongAnswers
          ? Object.freeze({ ...session, phase:"question", attemptCount:session.attemptCount + 1, hadWrongAnswer:true, selectedOptionId:optionId, feedback:"wrong" })
          : answerCurrentQuestion(session, optionId);
        publishSession();
        if (practiceProgress && backendSessionId && wrongQuestionIds.has(question.id)) {
          pendingWrong = { sessionId: backendSessionId, questionId: question.id };
          checkpointSaving = true;
          void practiceProgress.recordWrong(backendSessionId, question.id)
            .then(() => { pendingWrong = null; })
            .catch(error => publish({ kind: 'error', error }))
            .finally(() => { checkpointSaving = false; answering = false; });
        }
      } finally {
        if (!isCorrect && !checkpointSaving) answering = false;
      }
    },
    resume() {
      if (deferWrongAnswers) { resumeDeferred(); return; }
      if (!session || checkpointSaving || pendingWrong) return;
      session = resumeCurrentQuestion(session, { random });
      publishSession();
    },
    browseHistory,
    returnToQuestion() {
      if (view.kind === 'review' && !answering) publish({ kind: 'question', session });
    },
    reviewPrevious() { browseHistory(-1); },
    continueCurrent() {
      if (session) publishSession();
    },
    restart() {
      if (!session) return;
      if (practiceProgress) { void selectLevel(session.level); return; }
      backendSessionId = null;
      wrongQuestionIds.clear();
      answeredHistory = [];
      session = restartPracticeSession(session);
      publishSession();
    },
    chooseLevel() {
      if (embedded) {
        publish({ kind: "exit" });
        return;
      }
      deck = null;
      session = null;
      publish({ kind: "level-selection", levels: LEVELS });
    }
  };
}

export function renderPracticeView(view, { embedded = false, preferences } = {}) {
  const returnLabel = embedded ? "返回学习首页" : "返回等级选择";
  switch (view.kind) {
    case "level-selection": return renderLevelSelection(view.levels);
    case "question": return renderMeaningQuestion(view.session, preferences);
    case "review": return renderMeaningReview(view.session, preferences, view.usageIndex??0);
    case "history-review": return renderMeaningHistoryReview(view.session, view.question, preferences, { questionOnly: view.questionOnly, usageIndex:view.usageIndex??0 });
    case "complete": return renderMeaningComplete(view.session, { returnLabel: embedded ? '返回首页' : returnLabel });
    case "empty": return renderPracticeStatus(view.reason === "empty-level" ? `${view.level} 暂无已发布卡片。` : `${view.level} 的唯一含义不足四个，暂时无法开始练习。`, { returnLabel });
    case "error": return renderPracticeStatus("卡片加载失败，请检查服务后重试。", { error: true, retry: true, returnLabel });
    default: return renderPracticeStatus("正在加载卡片…", { busy: true, returnLabel });
  }
}

export function mountMeaningPracticeBrowserApp() {
  const root = document.querySelector("#app");
  if (!root) return;
  const favorites=createCardFavorites({root,api:createGrammarLibraryApi()});
  const controller = createMeaningPracticeController({
    practiceProgress: createPracticeProgressClient(),
    deferWrongAnswers: true,
    onChange(view) { root.innerHTML = renderPracticeView(view); void favorites.bind(); bindMeaningCardNavigation(root, direction => controller.browseHistory(direction)); },
    schedule(commit) { setTimeout(commit, 450); }
  });
  root.addEventListener("click", (event) => {
    const target = event.target instanceof Element ? event.target.closest("button") : null;
    if (!target || !root.contains(target)) return;
    if (target.dataset.level) controller.selectLevel(target.dataset.level);
    else if (target.dataset.meaningUsageIndex !== undefined) controller.selectUsage(Number(target.dataset.meaningUsageIndex));
    else if (target.dataset.optionId) controller.answer(target.dataset.optionId);
    else if (target.dataset.action === "resume") controller.resume();
    else if (target.dataset.action === "review-previous") controller.reviewPrevious();
    else if (target.dataset.action === "continue-current") controller.continueCurrent();
    else if (target.dataset.action === "restart") controller.restart();
    else if (target.dataset.action === "choose-level") controller.chooseLevel();
    else if (target.dataset.action === "retry") void controller.retry();
    else if (target.dataset.panelIndex) {
      const panel = target.closest("[data-role='study-panel']");
      const index = Number(target.dataset.panelIndex);
      const track = panel?.querySelector("[data-role='panel-track']");
      if (track) track.style.transform = `translateX(-${index * 100}%)`;
      panel?.querySelectorAll("[data-role='panel-dot']").forEach((dot, dotIndex) => dot.classList.toggle("is-active", dotIndex === index));
    }
  });
  void controller.start();
}
