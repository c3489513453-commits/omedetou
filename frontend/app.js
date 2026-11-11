import { createTextbookApi, learningBookFromTextbook } from './data/textbooks.js';
import { createGrammarLibraryApi } from './data/grammar-library.js';
import { createCardFavorites } from './lib/card-favorites.js';
import { mountGrammarLibrary } from './lib/grammar-library.js';
import { renderCardStage } from './components/page-shell.js';
import { mountTextbookPreview, mountTextbooks } from './lib/textbook-preview.js';
import { renderPracticeComplete } from './components/practice-complete.js';
import { renderTopBar } from './components/top-bar.js';
import { bindMeaningCardNavigation } from './lib/meaning-card-navigation.js';
import { renderAppShell } from "./components/app-shell.js";
import { renderLearningHome } from "./components/learning-home.js";
import { mountComprehensive } from './lib/comprehensive-app.js';
import { renderConnectionComplete, renderConnectionPractice, updateConnectionFeedback } from "./components/connection-practice.js";
import { renderPlaceholderPage } from "./components/placeholder-page.js";
import { renderPuzzleRewards } from "./components/puzzle-rewards.js";
import { renderPage, renderPageStatus } from "./components/page-shell.js";
import { renderGrammarCard } from "./components/grammar-card.js";
import { loadLearningCards } from "./data/learning-cards.js";
import { loadPuzzleRewards } from "./data/puzzle-rewards.js";
import { createPuzzlePreviewData } from "./data/puzzle-preview.js";
import { createPracticeProgressClient } from "./data/practice-progress.js";
import { filterConnectionsByLevel, loadConnectionExercises, shuffleConnectionOptions } from "./data/connection-exercises.js";
import { canonicalHash, navigateTo, resolveRoute } from "./lib/app-router.js";
import { createLearningScope } from "./lib/learning-scope.js";
import { collectLearningBooks, filterAuxiliaryDeck } from "./lib/learning-books.js";
import { getPostNavigationEffect, nextIndex, nextPanelIndex, resolveSwipe, resolveCardSwipe } from "./lib/navigation.js";
import { createAudioPlayer } from "./lib/audio-player.js";
import { buildPuzzleWeekState, resolveAdjacentPuzzleMonth, shiftPuzzleWeek, weekForDate } from "./lib/puzzle-week.js";
import { createMeaningPracticeController, renderPracticeView } from "./meaning-practice-app.js";
import { createAccountApi } from './data/account-api.js';
import { createAuthSession } from './lib/auth-session.js';
import { ACCOUNT_ROUTES, routeToken } from './lib/app-router.js';
import { bindAuthPageEvents, createAuthPageController, renderAuthPage } from './components/auth-pages.js';
import { PERSONAL_ROUTES, bindPersonalCenterEvents, createPersonalCenterController, renderPersonalPage } from './components/personal-center.js';

export function filterDeckByLevel(deck, level) {
  return Object.freeze({ ...deck, cards: Object.freeze(deck.cards.filter(card => card.source?.level === level)) });
}

export function positionForDeck(saved, length) {
  return Number.isInteger(saved) && saved >= 0 && saved < length ? saved : 0;
}

export function bindConnectionReviewSwipe(root, onReturn, { next = false } = {}) {
  const card = root.querySelector("[data-role='grammar-card']");
  let start = null;
  card?.addEventListener('pointerdown', event => {
    start = event.target?.closest?.('[data-role="study-panel"],button,a,input') ? null : { x: event.clientX, y: event.clientY, id: event.pointerId };
  });
  card?.addEventListener('pointerup', event => {
    const origin = start; start = null;
    if (!origin || origin.id !== event.pointerId) return;
    const dx = event.clientX - origin.x, dy = event.clientY - origin.y;
    if (dx >= 64 && Math.abs(dx) > Math.abs(dy) * 1.4) onReturn();
  });
  card?.addEventListener('pointercancel', () => { start = null; });
}

export function bindStudyPanelEvents(root, { onPanelChange = () => {}, initialPanels = [] } = {}) {
  root.querySelectorAll("[data-role='study-panel']").forEach((panel, panelIndex) => {
    let panelPointerStart = null;
    const slides = panel.querySelectorAll("[data-panel-kind]");
    const track = panel.querySelector("[data-role='panel-track']");
    const dots = panel.querySelectorAll("[data-role='panel-dot']");
    const show = (next, notify = true) => {
      const changed = next !== Number(panel.dataset.activePanel ?? 0);
      panel.dataset.activePanel = String(next);
      if (track) track.style.transform = `translateX(-${next * 100}%)`;
      dots.forEach((dot, index) => dot.classList.toggle("is-active", index === next));
      panel.querySelector("[data-role='panel-dots']")?.setAttribute("aria-label", `内容页 ${next + 1} / ${slides.length}`);
      if (changed && notify) onPanelChange(panel, next);
    };
    panel.addEventListener("pointerdown", event => {
      event.stopPropagation();
      panelPointerStart = { x: event.clientX, y: event.clientY, id: event.pointerId };
    });
    panel.addEventListener("pointerup", event => {
      event.stopPropagation();
      if (!panelPointerStart || panelPointerStart.id !== event.pointerId) return;
      const dx = event.clientX - panelPointerStart.x;
      const dy = event.clientY - panelPointerStart.y;
      panelPointerStart = null;
      if (Math.abs(dx) <= Math.abs(dy)) return;
      const direction = resolveSwipe(dx, 36);
      if (direction) show(nextPanelIndex(Number(panel.dataset.activePanel ?? 0), slides.length, direction));
    });
    panel.addEventListener("pointercancel", event => {
      event.stopPropagation();
      panelPointerStart = null;
    });
    dots.forEach(dot => dot.addEventListener("click", event => {
      event.stopPropagation();
      show(Number(dot.dataset.panelIndex));
    }));
    panel.addEventListener("keydown", event => {
      if (!["ArrowLeft", "ArrowRight"].includes(event.key)) return;
      event.preventDefault();
      event.stopPropagation();
      show(nextPanelIndex(Number(panel.dataset.activePanel ?? 0), slides.length, event.key === "ArrowRight" ? 1 : -1));
    });
    const initial = initialPanels[panelIndex];
    if (Number.isInteger(initial) && initial >= 0 && initial < slides.length) show(initial, false);
  });
}

function syncAudioButtons(root, { key, status }) {
  root.querySelectorAll('[data-audio-key]').forEach(button => {
    const playing = status === 'playing' && button.dataset.audioKey === key;
    button.classList.toggle('is-playing', playing);
    button.setAttribute('aria-pressed', String(playing));
  });
}

export function bindAudioEvents(root, audioPlayer, preferences) {
  root.querySelectorAll("[data-audio-url]").forEach(button => button.addEventListener("click", event => {
    event.stopPropagation();
    if (button.disabled) return;
    void audioPlayer.toggle(button.dataset.audioKey, button.dataset.audioUrl, preferences);
  }));
  const state = audioPlayer.state?.();
  if (state) syncAudioButtons(root, state);
}

export function createAppController({ deferWrongAnswers = false, root, windowLike = globalThis.window, storage = globalThis.localStorage, loadCards = loadLearningCards, loadConnections = loadConnectionExercises, loadPuzzles = loadPuzzleRewards, practiceProgress = null, createPractice = createMeaningPracticeController, renderPractice = renderPracticeView, audioPlayer = null, accountApi = createAccountApi(), authSession = null, textbookApi = null, grammarLibraryApi = createGrammarLibraryApi() }) {
  const scope = createLearningScope({ storage });
  const auth = authSession ?? createAuthSession({ accountApi, locationLike: windowLike.location });
  const player = audioPlayer ?? createAudioPlayer({
    createAudio: url => new windowLike.Audio(url),
    onStateChange: state => syncAudioButtons(root, state)
  });
  const favorites = createCardFavorites({root,api:grammarLibraryApi,onError:error=>handleAccountError(error,renderGeneration)});
  const positions = new Map();
  let homeBook = null;
  let grammarLibraryView = null;
  let availableBooks = [];
  let textbookCatalog = null, catalogPromise = null, textbookView = null;
  async function getCatalog() {
    if (!textbookApi) return null;
    const promise = catalogPromise ??= textbookApi.list();
    try { const catalog = await promise; if (catalogPromise === promise) textbookCatalog = catalog; return catalog; }
    catch (error) { if (catalogPromise === promise) catalogPromise = null; throw error; }
  }
  let learningRequest = 0;
  const selectedBook = deck => {
    if (textbookApi) {
      const item = textbookCatalog?.items.find(book => book.id === textbookCatalog.selected_id && book.status === 'ready');
      return item ? learningBookFromTextbook(item) : null;
    }
    const books = collectLearningBooks(deck);
    return books.find(book => book.display === scope.getCurrentBook(auth.getState().user?.id, books)) ?? null;
  };
  let selectedLearningAction = null;
  let comprehensiveResumeOnly = false;
  let cardDetailsVisible = false;
  let suppressCardClickUntil = 0;
  const auxiliaryScope = deck => {
    const bookTitle = selectedBook(deck)?.display;
    return bookTitle ? { bookTitle, levels: scope.getBookLevels(bookTitle) } : null;
  };
  const auxiliaryDeck = deck => {
    const selected = auxiliaryScope(deck);
    const filtered=selected ? filterAuxiliaryDeck(deck, selected.bookTitle, selected.levels) : filterDeckByLevel(deck, scope.getLevel());
    return resolveRoute(windowLike.location.hash)==='cards' ? { ...filtered, cards:filtered.cards.filter(card=>!card.source?.learning_modes || card.source.learning_modes.includes('cards')) } : filtered;
  };
  const auxiliaryLabel = deck => {
    const selected = auxiliaryScope(deck);
    return selected ? `${selectedBook(deck)?.title ?? selected.bookTitle} · ${selected.levels.join('、') || '全部等级'}` : scope.getLevel();
  };
  const cardPositionKey = () => {
    const selected = auxiliaryScope(grammarDeck);
    return selected ? JSON.stringify(selected) : scope.getLevel();
  };
  let deckPromise;
  let grammarDeck;
  let connectionPromise;
  let connectionState;
  let connectionAudioExercise;
  let cardBrowserComplete = false;
  let pointerStart = null;
  let renderGeneration = 0;
  let authPage;
  let personalPage;
  let repaintPreferences;
  const preferences = () => auth.getState().preferences;
  const captureCardView = () => ({
    scrollTop: root.querySelector("[data-role='grammar-card']")?.scrollTop ?? 0,
    panels: Array.from(root.querySelectorAll("[data-role='study-panel']"), panel => Number(panel.dataset.activePanel ?? 0))
  });
  const restoreCardScroll = view => { if (view) root.querySelector("[data-role='grammar-card']")?.scrollTo?.({ top: view.scrollTop, behavior: 'auto' }); };
  function autoplayCard(card, { example = true, forceTitle = false } = {}) {
    const clips = [];
    if ((forceTitle || card.content?.reading) && card.audio?.title?.url) clips.push({ kind: 'title', key: `${card.id}:title`, url: card.audio.title.url });
    const first = card.content?.usages?.[0]?.example;
    if (example && first?.ja && first.audio?.url) clips.push({ kind: 'example', key: `${card.id}:example:0`, url: first.audio.url });
    void player.autoplay?.(clips, forceTitle ? { ...preferences(), autoplay_title_audio: true } : preferences());
  }
  function onPanelChange(panel, index) {
    player.stop();
    const slide = panel.querySelectorAll('[data-panel-kind]')[index];
    const button = slide?.querySelector('[data-role="example-audio"]');
    if (button && !button.disabled) void player.autoplay?.([{ kind: 'example', key: button.dataset.audioKey, url: button.dataset.audioUrl }], preferences());
  }
  const routeTo = route => navigateTo(route, windowLike.location);
  function clearAccountCache() {
    favorites.reset();
    grammarLibraryView?.dispose(); grammarLibraryView = null;
    repaintPreferences = null;
    personalPage?.dispose(); personalPage = null;
    textbookView?.dispose(); textbookView = null; textbookCatalog = null; catalogPromise = null;
    deckPromise = null; grammarDeck = null; connectionPromise = null; connectionState = null; homeBook = null; availableBooks = []; selectedLearningAction = null; positions.clear(); pointerStart = null; player.stop();
  }
  function handleAccountError(error, generation = renderGeneration) {
    if (generation !== renderGeneration || !auth.handleError(error, windowLike.location.hash)) return false;
    clearAccountCache(); renderRoute(); return true;
  }
  function renderAccountRoute(route, generation) {
    const snapshot = auth.getState();
    authPage = createAuthPageController({ route, accountApi, authSession: auth, user: snapshot.user, reason: snapshot.reason,
      token: routeToken(windowLike.location.hash),
      onChange: state => {
        if (generation !== renderGeneration) return;
        root.innerHTML = renderAppShell(renderAuthPage(route, state), { route }); bindCommon(); bindAuthPageEvents(root, authPage);
      },
      onTokenUsed: () => windowLike.history?.replaceState?.(null, '', windowLike.location.hash.split('?')[0]),
      onNavigate: hash => { if (generation !== renderGeneration) return; clearAccountCache(); windowLike.location.hash = hash; renderRoute(); }
    });
    root.innerHTML = renderAppShell(renderAuthPage(route, authPage.getState()), { route }); bindCommon(); bindAuthPageEvents(root, authPage);
    void authPage.start();
  }
  function renderPersonalRoute(route, generation) {
    const paint = state => {
      if (generation !== renderGeneration) return;
      root.innerHTML = renderAppShell(renderPersonalPage(route, state), { route });
      bindCommon(); bindPersonalCenterEvents(root, personalPage);
    };
    personalPage = createPersonalCenterController({ route, accountApi, authSession: auth,
      token: routeToken(windowLike.location.hash), onChange: paint,
      onIdentityChanged: ({ guardOnly = false } = {}) => {
        if (guardOnly && auth.guard(windowLike.location.hash) === windowLike.location.hash) return false;
        clearAccountCache(); renderRoute(); return true;
      },
      onAccountError: error => handleAccountError(error, generation),
      onTokenUsed: () => windowLike.history?.replaceState?.(null, '', windowLike.location.hash.split('?')[0]),
      onNavigate: hash => { if (generation !== renderGeneration) return; clearAccountCache(); windowLike.location.hash = hash; renderRoute(); }
    });
    paint(personalPage.getState()); void personalPage.start();
  }
  const bindCommon = () => {
    for (const [action, initialTab] of [['switch-book', 'books'], ['edit-plan', 'plan']]) root.querySelector(`[data-action="${action}"]`)?.addEventListener('click', () => {
      if (!textbookApi || !textbookCatalog) return;
      const generation = renderGeneration;
      ++learningRequest;
      textbookView?.dispose();
      textbookView = mountTextbooks(root, { initialTab, currentBookTitle: homeBook?.title, live: { api: textbookApi, catalog: textbookCatalog },
        onSelection: item => { textbookCatalog = { ...textbookCatalog, selected_id: item.id }; catalogPromise = null; scope.setCurrentBook(auth.getState().user?.id, item.scope_title); },
        onError: error => handleAccountError(error, generation),
        onClose: () => { textbookView = null; catalogPromise = null; deckPromise = null; grammarDeck = null; connectionPromise = null; connectionState = null; void renderLearningRoute(generation); }
      });
    });
    root.querySelectorAll("[data-route]").forEach(button => button.addEventListener("click", () => {
      if (button.dataset.learningAction) {
        selectedLearningAction = button.dataset.learningAction;
        root.querySelectorAll('[data-learning-action]').forEach(action => action.setAttribute('aria-pressed', String(action.dataset.learningAction === selectedLearningAction)));
      }
      routeTo(button.dataset.route);
    }));
    root.querySelectorAll("[data-level]").forEach(button => button.addEventListener("click", () => { scope.setLevel(button.dataset.level); renderRoute(); }));
    root.querySelectorAll("[data-book-level]").forEach(button => button.addEventListener("click", () => {
      const level = button.dataset.bookLevel;
      if (!homeBook?.levels.includes(level)) return;
      const selected = scope.getBookLevels(homeBook.display);
      scope.setBookLevels(homeBook.display, selected.includes(level) ? selected.filter(item => item !== level) : [...selected, level]);
      root.innerHTML = renderAppShell(renderLearningHome({ book: homeBook, selectedLevels: scope.getBookLevels(homeBook.display), selectedAction: selectedLearningAction }), { route: "learning" });
      bindCommon();
    }));
  };

  async function renderLearningRoute(generation) {
    const request = ++learningRequest;
    root.innerHTML = renderAppShell(renderLearningHome({ status: "loading" }), { route: "learning" });
    bindCommon();
    try {
      favorites.reset();
      if (textbookApi) {
        catalogPromise = null;
        deckPromise = null;
        grammarDeck = null;
        connectionPromise = null;
      }
      const deck = await getDeck();
      if (generation !== renderGeneration || request !== learningRequest || resolveRoute(windowLike.location.hash) !== "learning") return;
      const books = collectLearningBooks(deck);
      availableBooks = books;
      homeBook = selectedBook(deck);
      if (!textbookApi && homeBook && practiceProgress?.startComprehensive) {
        const progress = await practiceProgress.startComprehensive(homeBook.display);
        if (generation !== renderGeneration || request !== learningRequest) return;
        homeBook = { ...homeBook, ...progress };
      }
      if (homeBook) scope.setBookLevels(homeBook.display, scope.getBookLevels(homeBook.display).filter(level => homeBook.levels.includes(level)));
      root.innerHTML = renderAppShell(renderLearningHome({ book: homeBook, selectedLevels: homeBook ? scope.getBookLevels(homeBook.display) : [], selectedAction: selectedLearningAction, status: homeBook ? "ready" : "empty" }), { route: "learning" });
      bindCommon();
    } catch (error) {
      if (generation !== renderGeneration || request !== learningRequest || handleAccountError(error, generation)) return;
      root.innerHTML = renderAppShell(renderLearningHome({ status: "error" }), { route: "learning" });
      bindCommon();
      root.querySelector('[data-action="retry-learning-books"]')?.addEventListener("click", () => void renderLearningRoute(generation));
    }
  }

  function bindCardEvents(filtered, { initialPanels = [] } = {}) {
    const level = cardPositionKey();
    const card = root.querySelector("[data-role='grammar-card']");
    card?.addEventListener("pointerdown", event => {
      pointerStart = event.target?.closest?.('button,a,input,[data-role="study-panel"]') ? null : { x: event.clientX, y: event.clientY, id: event.pointerId };
    });
    card?.addEventListener("pointerup", event => {
      if (!pointerStart || pointerStart.id !== event.pointerId) return;
      const dx = event.clientX - pointerStart.x, dy = event.clientY - pointerStart.y; pointerStart = null;
      if (Math.abs(dx) > 8 || Math.abs(dy) > 8) suppressCardClickUntil = Date.now() + 400;
      if (Math.abs(dx) <= Math.abs(dy)) return;
      const direction = resolveCardSwipe(dx); if (direction) navigateCard(filtered, direction);
    });
    card?.addEventListener("pointercancel", () => { pointerStart = null; suppressCardClickUntil = Date.now() + 400; });
    const toggleDetails = () => {
      cardDetailsVisible = !cardDetailsVisible;
      renderCard(filtered, null, { preserveView: true });
      const detail = root.querySelector("[data-role='grammar-card']");
      detail?.scrollTo?.({ top: 0, behavior: 'auto' });
      detail?.focus?.({ preventScroll: true });
    };
    card?.addEventListener('click', event => {
      if (Date.now() < suppressCardClickUntil || event.target?.closest?.('button,a,input,[data-role="study-panel"]')) return;
      toggleDetails();
    });
    card?.addEventListener('keydown', event => {
      if (event.target !== card || !['Enter',' '].includes(event.key)) return;
      event.preventDefault(); toggleDetails();
    });
    root.querySelector("[data-action='exit']")?.addEventListener("click", () => routeTo("learning"));
    bindAudioEvents(root, player, preferences()); void favorites.bind();
    bindStudyPanelEvents(root, { onPanelChange, initialPanels });
    positions.set(level, positionForDeck(positions.get(level), filtered.cards.length));
  }

  function renderCard(filtered, effect = null, { preserveView = false } = {}) {
    const view = preserveView ? captureCardView() : null;
    const level = cardPositionKey(); const index = positionForDeck(positions.get(level), filtered.cards.length); positions.set(level, index);
    root.innerHTML = renderPage(filtered.cards[index], { current: index + 1, total: filtered.cards.length }, preferences(), { preview: !cardDetailsVisible });
    const activeCard = root.querySelector("[data-role='grammar-card']");
    activeCard?.setAttribute?.('tabindex', '0');
    activeCard?.setAttribute?.('aria-label', `${filtered.cards[index].content.grammar}，点击或按回车${cardDetailsVisible ? '返回简览' : '查看详情'}`);
    bindCardEvents(filtered, { initialPanels: view?.panels });
    restoreCardScroll(view);
    repaintPreferences = () => renderCard(filtered, null, { preserveView: true });
    if (!preserveView) {
      const card = filtered.cards[index];
      const clips = card.audio?.title?.url ? [{ kind: 'title', key: `${card.id}:title`, url: card.audio.title.url }] : [];
      void player.autoplay?.(clips, { ...preferences(), autoplay_title_audio: true, autoplay_example_audio: false });
    }
    if (effect) root.querySelector("[data-role='grammar-card']")?.scrollTo({ top: effect.scrollTop, behavior: "auto" });
  }

  function navigateCard(filtered, direction) {
    if (cardBrowserComplete || !filtered.cards.length) return;
    player.stop();
    cardDetailsVisible = false;
    const position = positionForDeck(positions.get(cardPositionKey()), filtered.cards.length);
    if (direction > 0 && position === filtered.cards.length - 1) {
      cardBrowserComplete = true;
      positions.set(cardPositionKey(), 0);
      const paintComplete = () => {
        root.innerHTML = renderPracticeComplete();
        root.querySelector("[data-action='exit']")?.addEventListener('click', () => routeTo('learning'));
      };
      paintComplete(); repaintPreferences = paintComplete;
      void player.completion?.(preferences());
      return;
    }
    const level = cardPositionKey(); positions.set(level, nextIndex(positionForDeck(positions.get(level), filtered.cards.length), filtered.cards.length, direction));
    renderCard(filtered, getPostNavigationEffect());
  }

  async function getDeck() {
    deckPromise ??= loadCards();
    const requestedDeck = deckPromise;
    try {
      const [deck] = await Promise.all([requestedDeck, getCatalog()]);
      return deck;
    } catch (error) {
      if (deckPromise === requestedDeck) deckPromise = null;
      throw error;
    }
  }

  async function renderCards(generation = renderGeneration) {
    cardBrowserComplete = false;
    cardDetailsVisible = false;
    suppressCardClickUntil = 0;
    root.innerHTML = renderPageStatus("正在加载卡片…", { busy: true });
    try {
      const loadedDeck = await getDeck();
      if (generation !== renderGeneration) return;
      grammarDeck = loadedDeck;
      const scoped = auxiliaryDeck(grammarDeck);
      const filtered = { ...scoped, cards: scoped.cards.filter(card => !card.source?.learning_modes || card.source.learning_modes.includes('cards')) };
      const showEmpty = message => {
        root.innerHTML = renderPageStatus(message, { action: { name: "exit", label: "返回学习首页" } });
        root.querySelector("[data-action='exit']")?.addEventListener("click", () => routeTo("learning"));
      };
      if (!grammarDeck.cards.length) { showEmpty("暂无已发布卡片。"); return; }
      if (!filtered.cards.length) { showEmpty(`当前 ${auxiliaryLabel(grammarDeck)} 暂无已发布卡片。`); return; }
      renderCard(filtered);
    } catch (error) {
      if (generation !== renderGeneration || handleAccountError(error, generation)) return;
      console.error(error);
      root.innerHTML = renderPageStatus("卡片加载失败，请稍后重试。", { error: true, action: { name: "retry", label: "重新加载" } });
      root.querySelector("[data-action='retry']")?.addEventListener("click", () => { void renderCards(); });
    }
  }

  function bindPracticeEvents(practice, { initialPanels = [] } = {}) {
    root.querySelectorAll("button").forEach(button => button.addEventListener("click", event => {
      const target = event.currentTarget;
      if (target.dataset.meaningUsageIndex !== undefined) practice.selectUsage(Number(target.dataset.meaningUsageIndex));
      else if (target.dataset.optionId) practice.answer(target.dataset.optionId);
      else if (target.dataset.action === "resume") practice.resume();
      else if (target.dataset.action === "review-previous") practice.reviewPrevious();
      else if (target.dataset.action === "continue-current") practice.continueCurrent();
      else if (target.dataset.action === "restart") practice.restart();
      else if (target.dataset.action === "choose-level") practice.chooseLevel();
      else if (target.dataset.action === "retry") void practice.retry();
    }));
    bindAudioEvents(root, player, preferences()); void favorites.bind();
    bindStudyPanelEvents(root, { onPanelChange, initialPanels });
  }

  function renderMeaningPractice(generation) {
    let practice;
    let presentation;
    let currentView;
    let lastAnswerFeedback;
    const onChange = (view, { preserveView = false } = {}) => {
      if (generation !== renderGeneration || resolveRoute(windowLike.location.hash) !== "meaning-practice") return;
      if (view.kind === 'error' && handleAccountError(view.error, generation)) return;
      if (view.kind === "exit") { routeTo("learning"); return; }
      currentView = view;
      const cardView = preserveView ? captureCardView() : null;
      const question = view.question ?? view.session?.questions?.[view.session.currentIndex];
      const feedback = view.session?.feedback;
      const feedbackKey = view.kind === 'question' && ['correct','wrong'].includes(feedback) ? `${question?.id}:${view.session?.selectedOptionId}:${feedback}` : null;
      if (feedbackKey && feedbackKey !== lastAnswerFeedback) void player.feedback?.(feedback === 'correct', preferences());
      lastAnswerFeedback = feedbackKey;
      const nextPresentation = `${view.kind}:${question?.id ?? ''}:${view.usageIndex??0}`;
      const changed = presentation !== nextPresentation;
      if (changed) player.stop();
      presentation = nextPresentation;
      root.innerHTML = renderPractice(view, { embedded: true, preferences: preferences() });
      bindPracticeEvents(practice, { initialPanels: cardView?.panels });
      bindMeaningCardNavigation(root, direction => practice.browseHistory(direction));
      if (view.kind === 'review') {
        const detail = root.querySelector('[data-role="grammar-card"]');
        detail?.setAttribute('tabindex', '0');
        detail?.setAttribute('aria-label', '语法详情，点击或按回车返回本题作答页');
        detail?.addEventListener('click', event => {
          if (!event.target.closest?.('button, [data-role="study-panel"]')) practice.returnToQuestion();
        });
        detail?.addEventListener('keydown', event => {
          if (event.target === detail && ['Enter', ' '].includes(event.key)) { event.preventDefault(); practice.returnToQuestion(); }
        });
      }
      restoreCardScroll(cardView);
      if (changed && question?.card && ['question', 'review', 'history-review'].includes(view.kind)) autoplayCard(['review','history-review'].includes(view.kind)?question.usageCards?.[view.usageIndex??0]??question.card:question.card, { example: false, forceTitle: true });
      if (changed && view.kind === 'complete') void player.completion?.(preferences());
    };
    practice = createPractice({
      initialLevel: scope.getLevel(),
      deferWrongAnswers,
      learningScope: auxiliaryScope(grammarDeck),
      resolveLearningScope: auxiliaryScope,
      loadCards: getDeck,
      practiceProgress,
      onChange,
      schedule: commit => (windowLike.setTimeout ?? globalThis.setTimeout)(commit, 450)
    });
    repaintPreferences = () => { if (currentView) onChange(currentView, { preserveView: true }); };
    void practice.start();
  }

  function renderConnectionState(feedbackOnly = false) {
    const generation = renderGeneration;
    repaintPreferences = () => { if (generation === renderGeneration) renderConnectionState(); };
    const { exercises, index, selectedOptionId, answeredCorrect, complete } = connectionState;
    if (feedbackOnly && !complete && !connectionState.reviewCard && !connectionState.historyExercise && !connectionState.saveError &&
        updateConnectionFeedback(root, { ...connectionState, exercise: exercises[index] })) return;
    if (complete) {
      root.innerHTML = renderConnectionComplete();
      root.querySelector("[data-action='exit']")?.addEventListener('click', () => routeTo('learning'));
      if (!connectionState.completionAnnounced) {
        connectionState = { ...connectionState, completionAnnounced: true };
        void player.completion?.(preferences());
      }
      return;
    }
    const historyExercise = connectionState.historyExercise;
    const historyCard = historyExercise && (!deferWrongAnswers || connectionState.historyDetail) ? historyExercise.reviewCard : null;
    const displayedExercise = deferWrongAnswers && historyExercise ? historyExercise : exercises[index];
    const displayedAnswer = deferWrongAnswers && historyExercise ? historyExercise.answerSnapshot : null;
    if ((historyCard || connectionState.reviewCard) && !complete) {
      const reviewAction = historyCard ? 'continue-current-connection' : 'resume-connection';
      root.innerHTML = `<main class="app-shell app-shell--card-browser connection-card-shell">${renderTopBar({ current: index, total: exercises.length, label: '接续练习进度', exitAction: deferWrongAnswers ? 'exit' : reviewAction, exitLabel: deferWrongAnswers ? '退出练习' : '返回当前题' })}${renderCardStage(renderGrammarCard(historyCard ?? connectionState.reviewCard, preferences()), { neighbors: exercises.length > 1, swipe: deferWrongAnswers, swipeRole: 'connection-swipe-card' })}${connectionState.saveError ? '<button class="practice-primary" data-action="retry-connection-wrong">错题记录保存失败，重试</button>' : ''}<footer class="app-brand">おめでどう</footer></main>`;
      bindAudioEvents(root, player, preferences()); void favorites.bind();
      bindStudyPanelEvents(root, { onPanelChange });
    } else {
      root.innerHTML = complete
        ? renderConnectionComplete({ total: exercises.length, reward: connectionState.reward })
        : renderConnectionPractice({ exercise: displayedExercise, previousExercise: index > 0 ? exercises[index - 1] : null, current: index + 1, total: exercises.length, selectedOptionId: displayedAnswer?.selectedOptionId ?? selectedOptionId, answeredCorrect: displayedAnswer?.answeredCorrect ?? answeredCorrect, translationVisible: historyExercise && deferWrongAnswers ? connectionState.historyTranslationVisible ?? displayedAnswer?.translationVisible : connectionState.translationVisible, saving: connectionState.saving, saveError: connectionState.saveError, preferences: preferences() });
      bindAudioEvents(root, player, preferences()); void favorites.bind();
      if (!complete && connectionAudioExercise !== exercises[index]) {
        connectionAudioExercise = exercises[index];
        player.stop();
        const card = exercises[index].reviewCard;
        if (card?.audio?.title?.url) void player.autoplay?.([{ kind: 'title', key: `${card.id}:title`, url: card.audio.title.url }], { ...preferences(), autoplay_title_audio: true });
      }
    }
    function browseConnectionHistory(direction) {
      if (generation !== renderGeneration || connectionState.saving) return;
      const position = historyExercise ? exercises.indexOf(historyExercise) : index;
      const target = position + direction;
      if (target < 0 || target > index) return;
      player.stop(); connectionState = { ...connectionState, historyExercise:target < index ? exercises[target] : null, historyDetail:false, historyTranslationVisible:undefined, reviewCard:null };
      renderConnectionState();
    }
    root.querySelector("[data-action='exit']")?.addEventListener("click", () => routeTo("learning"));
    root.querySelector("[data-action='review-previous-connection']")?.addEventListener("click", () => {
      if (deferWrongAnswers) { browseConnectionHistory(-1); return; }
      if (generation !== renderGeneration || index < 1 || connectionState.answeredCorrect || connectionState.saving || !exercises[index - 1].reviewCard) return;
      player.stop();
      connectionState = { ...connectionState, historyExercise: exercises[index - 1] };
      renderConnectionState();
      autoplayCard(exercises[index - 1].reviewCard);
    });
    const returnToConnectionQuestion = () => {
      if (generation !== renderGeneration || connectionState?.saving || connectionState?.saveError) return;
      player.stop();
      if (deferWrongAnswers && historyExercise) { browseConnectionHistory(1); return; }
      if (deferWrongAnswers && !historyCard && !connectionState.answeredCorrect) {
        connectionState = { ...connectionState, reviewCard:null }; renderConnectionState(); return;
      }
      if (deferWrongAnswers && !historyCard && connectionState.needsReview) {
        const reordered = [...exercises]; reordered.push(...reordered.splice(index, 1).map(exercise => ({ ...exercise, firstAttemptWrong:exercise.firstAttemptWrong || connectionState.firstAttemptCorrect === false })));
        connectionState = { ...connectionState, exercises: reordered, reviewCard:null, selectedOptionId:null, answeredCorrect:false, needsReview:false, firstAttemptCorrect:null };
        renderConnectionState(); return;
      }
      if (deferWrongAnswers && !historyCard && connectionState.answeredCorrect) { void advanceConnection(); return; }
      connectionState = historyCard
        ? { ...connectionState, historyExercise: null }
        : { ...connectionState, reviewCard: null, selectedOptionId: null, answeredCorrect: false, needsReview: false };
      renderConnectionState();
    };
    root.querySelector('[data-action="retry-connection-wrong"]')?.addEventListener('click', async () => {
      if (connectionState.saving) return;
      connectionState = { ...connectionState, saving:true };
      try { await practiceProgress.recordWrong(connectionState.backendSessionId, exercises[index].id);
        if (generation !== renderGeneration) return;
        connectionState = { ...connectionState, saving:false,saveError:null }; renderConnectionState();
      } catch (error) { if (generation !== renderGeneration || handleAccountError(error, generation)) return; connectionState = { ...connectionState,saving:false,saveError:error }; renderConnectionState(); }
    });
    root.querySelector("[data-action='continue-current-connection']")?.addEventListener("click", returnToConnectionQuestion);
    root.querySelector("[data-action='resume-connection']")?.addEventListener("click", returnToConnectionQuestion);
    if (historyCard || connectionState.reviewCard) {
      if (deferWrongAnswers) {
        bindMeaningCardNavigation(root, direction => {
          if (direction < 0) browseConnectionHistory(-1);
          else returnToConnectionQuestion();
        }, { selector: '[data-role="connection-swipe-card"]' });
        const detail = root.querySelector("[data-role='grammar-card']");
        const showQuestion = () => {
          if (connectionState.saving) return;
          player.stop();
          connectionState = historyExercise ? { ...connectionState, historyDetail: false } : { ...connectionState, reviewCard: null };
          renderConnectionState();
        };
        detail?.setAttribute?.('tabindex', '0');
        detail?.setAttribute?.('aria-label', '语法详情，点击或按回车返回本题作答页');
        detail?.addEventListener('click', event => {
          if (!event.target.closest?.('button, a, [data-role="study-panel"]')) showQuestion();
        });
        detail?.addEventListener('keydown', event => {
          if (event.target === detail && ['Enter', ' '].includes(event.key)) { event.preventDefault(); showQuestion(); }
        });
      } else bindConnectionReviewSwipe(root, returnToConnectionQuestion);
    }
    if (!historyCard && !connectionState.reviewCard && !complete) {
      bindMeaningCardNavigation(root, direction => {
        if (deferWrongAnswers && historyExercise) { browseConnectionHistory(direction); return; }
        if (direction < 0 && deferWrongAnswers) { browseConnectionHistory(-1); return; }
        if (direction > 0 && deferWrongAnswers && connectionState.answeredCorrect) { returnToConnectionQuestion(); return; }
        if (direction >= 0 || index < 1 || connectionState.saving || connectionState.answeredCorrect || !exercises[index - 1].reviewCard) return;
        player.stop(); connectionState = { ...connectionState, historyExercise:exercises[index - 1] };
        renderConnectionState(); autoplayCard(exercises[index - 1].reviewCard);
      }, { selector:'[data-role="connection-swipe-card"]' });
    }
    const openConnectionDetail = () => {
      if (generation !== renderGeneration || connectionState.saving || complete || !displayedExercise.reviewCard) return;
      player.stop(); connectionState = deferWrongAnswers && historyExercise
        ? { ...connectionState, historyDetail:true }
        : { ...connectionState, reviewCard:displayedExercise.reviewCard, needsReview:connectionState.needsReview || (deferWrongAnswers && !connectionState.answeredCorrect) };
      renderConnectionState(); autoplayCard(displayedExercise.reviewCard, { example: false, forceTitle: true });
    };
    root.querySelector("[data-action='open-connection-detail']")?.addEventListener('click', openConnectionDetail);
    if (deferWrongAnswers && !historyCard && !connectionState.reviewCard) {
      root.querySelector('.connection-question-card')?.addEventListener('click', event => {
        if (!event.target.closest?.('button, a, [data-role="study-panel"]')) openConnectionDetail();
      });
    }
    root.querySelector("[data-action='toggle-connection-translation']")?.addEventListener("click", () => {
      if (generation !== renderGeneration) return;
      connectionState = deferWrongAnswers && historyExercise
        ? { ...connectionState, historyTranslationVisible:!(connectionState.historyTranslationVisible ?? displayedAnswer?.translationVisible) }
        : { ...connectionState, translationVisible: !connectionState.translationVisible };
      renderConnectionState();
    });
    root.querySelectorAll("[data-connection-option-id]").forEach(button => button.addEventListener("click", () => {
      if ((deferWrongAnswers && historyExercise) || generation !== renderGeneration || !connectionState || connectionState.index !== index || connectionState.answeredCorrect || connectionState.saving || connectionState.pendingCompletion) return;
      const selectedOptionId = button.dataset.connectionOptionId;
      const correct = selectedOptionId === exercises[index].correctOptionId;
      void player.feedback?.(correct, preferences());
      connectionState = {
        ...connectionState,
        selectedOptionId,
        answeredCorrect: correct,
        answerToken: {},
        needsReview: connectionState.needsReview || !correct,
        firstAttemptCorrect: exercises[index].firstAttemptWrong ? false : connectionState.firstAttemptCorrect ?? correct
      };
      if (deferWrongAnswers && !correct) {
        connectionState = { ...connectionState, needsReview:true };
        renderConnectionState(true);
        if (practiceProgress?.recordWrong && connectionState.backendSessionId) {
          const failedState = connectionState;
          connectionState = { ...connectionState, saving:true };
          void practiceProgress.recordWrong(failedState.backendSessionId, exercises[index].id).then(() => {
            if (generation === renderGeneration && connectionState?.reviewCard === failedState.reviewCard) connectionState = { ...connectionState, saving:false };
          }).catch(error => { if (generation !== renderGeneration || handleAccountError(error, generation)) return; connectionState = { ...connectionState,saving:false,saveError:error }; renderConnectionState(); });
        }
        return;
      }
      renderConnectionState(true);
      if (correct) {
        const answerToken = connectionState.answerToken;
        (windowLike.setTimeout ?? globalThis.setTimeout)(() => {
          if (generation !== renderGeneration || connectionState?.exercises !== exercises || connectionState.answerToken !== answerToken || connectionState.index !== index || connectionState.complete || connectionState.reviewCard || !connectionState.answeredCorrect || connectionState.saving || connectionState.pendingCompletion) return;
          if (connectionState.needsReview && exercises[index].reviewCard) {
            connectionState = { ...connectionState, reviewCard: exercises[index].reviewCard };
            renderConnectionState();
            autoplayCard(connectionState.reviewCard, { example: false, forceTitle: true });
          } else void advanceConnection();
        }, deferWrongAnswers ? 450 : 1500);
      }
    }));
    async function advanceConnection() {
      if (generation !== renderGeneration) return;
      const answered = connectionState;
      if (!answered) return;
      if (answered.complete || !answered.answeredCorrect || answered.saving) return;
      const question = answered.exercises[answered.index];
      let pending = answered.pendingCompletion ?? Object.freeze({
        sessionId: answered.backendSessionId,
        questionId: question.id,
        isCorrect: answered.firstAttemptCorrect ?? answered.selectedOptionId === question.correctOptionId,
        questionSaved: false
      });
      connectionState = { ...answered, pendingCompletion: pending, saving: true, saveError: null };
      renderConnectionState(true);
      try {
        if (practiceProgress && pending.sessionId && !pending.questionSaved) {
          await practiceProgress.completeQuestion(pending.sessionId, pending.questionId, pending.isCorrect);
          if (generation !== renderGeneration) return;
          pending = Object.freeze({ ...pending, questionSaved: true });
        }
        const nextIndex = answered.index + 1;
        const reward = nextIndex >= answered.exercises.length && practiceProgress && pending.sessionId ? (await practiceProgress.completeSession(pending.sessionId)).reward : null;
        if (generation !== renderGeneration) return;
        const saved = { ...answered, exercises:deferWrongAnswers ? answered.exercises.map((exercise,position) => position === answered.index ? { ...exercise, answerSnapshot:{selectedOptionId:answered.selectedOptionId,answeredCorrect:answered.answeredCorrect,translationVisible:answered.translationVisible} } : exercise) : answered.exercises, pendingCompletion: null, saving: false, saveError: null };
        connectionState = nextIndex >= answered.exercises.length
          ? { ...saved, complete: true, reward }
          : { ...saved, index: nextIndex, selectedOptionId: null, answeredCorrect: false, firstAttemptCorrect: null, needsReview: false, translationVisible: false, reviewCard: null };
        renderConnectionState();
      } catch (error) {
        if (generation !== renderGeneration || handleAccountError(error, generation)) return;
        console.error(error);
        connectionState = { ...answered, pendingCompletion: pending, saving: false, saveError: error };
        renderConnectionState();
      }
    }
    root.querySelector("[data-action='next-connection']")?.addEventListener("click", () => {
      if (generation !== renderGeneration || connectionState?.exercises !== exercises || connectionState.index !== index || connectionState.complete || !connectionState.answeredCorrect || connectionState.saving) return;
      if (connectionState?.needsReview && !connectionState.reviewCard && exercises[index]?.reviewCard) {
        connectionState = { ...connectionState, reviewCard: exercises[index].reviewCard };
        renderConnectionState();
        autoplayCard(connectionState.reviewCard);
        return;
      }
      return advanceConnection();
    });
    root.querySelector("[data-action='restart-connection']")?.addEventListener("click", () => {
      void renderConnectionPracticeRoute(renderGeneration);
    });
  }

  async function renderConnectionPracticeRoute(generation) {
    root.innerHTML = renderPageStatus("正在加载接续练习…", { busy: true });
    try {
      connectionPromise ??= loadConnections();
      const [deck, connectionDocument] = await Promise.all([getDeck(), connectionPromise]);
      if (generation !== renderGeneration || resolveRoute(windowLike.location.hash) !== "connection-practice") return;
      const selectedScope = auxiliaryScope(deck);
      const selectedIds = new Set(auxiliaryDeck(deck).cards.map(card => card.parent_id ?? card.id));
      const exercises = (selectedScope ? connectionDocument.exercises.filter(exercise => selectedIds.has(exercise.cardId)) : filterConnectionsByLevel(connectionDocument, deck, scope.getLevel())).map(exercise => {
        const candidates = deck.cards.filter(card => (card.parent_id ?? card.id) === exercise.cardId);
        const card = candidates.find(card => card.content?.usages?.some(usage => usage.example?.ja === exercise.originalSentence)) ?? candidates.find(card => card.usage_index === exercise.usageIndex) ?? candidates[exercise.usageIndex] ?? candidates[0];
        const example = card?.content?.usages?.find(usage => usage.example?.ja === exercise.originalSentence)?.example ?? card?.content?.usages?.[0]?.example;
        return shuffleConnectionOptions({ ...exercise, reviewCard: card?.content ? card : null, grammarHighlights: exercise.grammarHighlights?.length ? exercise.grammarHighlights : example?.highlights ?? [] });
      });
      if (!exercises.length) {
        root.innerHTML = renderPageStatus(`当前 ${auxiliaryLabel(deck)} 暂无已发布接续练习。`, { action: { name: "exit", label: "返回学习首页" } });
        root.querySelector("[data-action='exit']")?.addEventListener("click", () => routeTo("learning"));
        return;
      }
      let activeExercises = exercises;
      let backendSessionId = null;
      if (practiceProgress) {
        const remote = selectedScope
          ? await practiceProgress.start('connection', selectedScope.levels.length === 1 ? selectedScope.levels[0] : 'ALL', exercises.map(exercise => exercise.id), selectedScope)
          : await practiceProgress.start("connection", scope.getLevel(), exercises.map(exercise => exercise.id));
        if (generation !== renderGeneration) return;
        backendSessionId = remote.id;
        const pendingIds = remote.items.filter(item => item.status === "pending").sort((a, b) => a.position - b.position).map(item => item.question_id);
        const byId = new Map(exercises.map(exercise => [exercise.id, exercise]));
        activeExercises = pendingIds.map(id => byId.get(id)).filter(Boolean);
        if (!activeExercises.length) {
          const complete = await practiceProgress.completeSession(backendSessionId);
          if (generation !== renderGeneration) return;
          connectionState = { exercises: [], index: 0, selectedOptionId: null, answeredCorrect: false, complete: true, backendSessionId, reward: complete.reward };
          renderConnectionState(); return;
        }
      }
      connectionState = { exercises: activeExercises, index: 0, selectedOptionId: null, answeredCorrect: false, complete: false, backendSessionId, reward: null };
      renderConnectionState();
    } catch (error) {
      if (generation !== renderGeneration || handleAccountError(error, generation)) return;
      console.error(error);
      connectionPromise = null;
      root.innerHTML = renderPageStatus("接续练习加载失败，请稍后重试。", { error: true, action: { name: "retry", label: "重新加载" } });
      root.querySelector("[data-action='retry']")?.addEventListener("click", () => { void renderConnectionPracticeRoute(generation); });
    }
  }

  async function renderPuzzleRoute(generation, month = "current") {
    root.innerHTML = renderAppShell(renderPageStatus("正在打开本月拼图…", { busy: true }), { route: "rewards" });
    bindCommon();
    try {
      let data = await loadPuzzles({ month });
      if (generation !== renderGeneration || resolveRoute(windowLike.location.hash) !== "rewards") return;
      const now = new Date();
      const today = `${now.getFullYear()}-${String(now.getMonth()+1).padStart(2,"0")}-${String(now.getDate()).padStart(2,"0")}`;
      if (new URLSearchParams(windowLike.location.search ?? "").get("puzzlePreview") === "1") data = createPuzzlePreviewData(month, today);
      const state = { week: buildPuzzleWeekState({ yearMonth: data.year_month, today }), selectedDate: null };
      const paint = () => {
        root.innerHTML = renderAppShell(renderPuzzleRewards(data, state), { route: "rewards" });
        bindCommon();
        root.querySelectorAll("[data-puzzle-month]").forEach(button => button.addEventListener("click", event => { event.stopPropagation(); void renderPuzzleRoute(generation, button.dataset.puzzleMonth); }));
        root.querySelector("[data-action='retry-puzzle']")?.addEventListener("click", event => { event.stopPropagation(); void renderPuzzleRoute(generation, month); });
        root.querySelectorAll("[data-puzzle-date]").forEach(button => button.addEventListener("click", event => {
          event.stopPropagation();
          const date = button.dataset.puzzleDate;
          const record = data.calendar?.find(item => item.date === date);
          if (!date || record?.mark !== "solid") return;
          state.selectedDate = state.selectedDate === date ? null : date;
          state.week = weekForDate(data.year_month, date, today);
          paint();
        }));
        root.querySelector("[data-action='puzzle-prev-week']")?.addEventListener("click", event => { event.stopPropagation(); state.week = shiftPuzzleWeek(state.week, -1); state.selectedDate = null; paint(); });
        root.querySelector("[data-action='puzzle-next-week']")?.addEventListener("click", event => { event.stopPropagation(); state.week = shiftPuzzleWeek(state.week, 1); state.selectedDate = null; paint(); });
        const week = root.querySelector(".puzzle-week"); let start = null;
        week?.addEventListener("pointerdown", event => { start = { x:event.clientX, y:event.clientY, id:event.pointerId }; });
        week?.addEventListener("pointerup", event => { if(!start||start.id!==event.pointerId)return; const dx=event.clientX-start.x,dy=event.clientY-start.y;start=null;if(Math.abs(dx)<=Math.abs(dy)||Math.abs(dx)<36)return;state.week=shiftPuzzleWeek(state.week,dx<0?1:-1);state.selectedDate=null;paint(); });
        const stage = root.querySelector(".puzzle-stage"); let monthStart = null;
        stage?.addEventListener("pointerdown", event => { monthStart={x:event.clientX,y:event.clientY,id:event.pointerId}; });
        stage?.addEventListener("pointerup", event => { if(!monthStart||monthStart.id!==event.pointerId)return;const dx=event.clientX-monthStart.x,dy=event.clientY-monthStart.y;monthStart=null;if(Math.abs(dx)<=Math.abs(dy)||Math.abs(dx)<48)return;const target=resolveAdjacentPuzzleMonth(data.months,data.year_month,dx<0?1:-1);if(target)void renderPuzzleRoute(generation,target); });
        root.querySelector("[data-puzzle-clear]")?.addEventListener("click", event => { if(event.target.closest?.("button"))return;if(state.selectedDate){state.selectedDate=null;paint();} });
      };
      paint();
    } catch (error) {
      if (generation !== renderGeneration || handleAccountError(error, generation)) return;
      console.error(error);
      root.innerHTML = renderAppShell(renderPageStatus("拼图加载失败，请稍后重试。", { error: true, action: { name: "retry-puzzle", label: "重新加载" } }), { route: "rewards" });
      bindCommon();
      root.querySelector("[data-action='retry-puzzle']")?.addEventListener("click", () => { void renderPuzzleRoute(generation, month); });
    }
  }

  function renderRoute() {
    grammarLibraryView?.dispose(); grammarLibraryView = null;
    textbookView?.dispose(); textbookView = null;
    player.stop();
    repaintPreferences = null;
    // Both supported saved theme choices use the v1 light design tokens.
    if (root.style) root.style.colorScheme = 'light';
    authPage?.dispose(); authPage = null;
    personalPage?.dispose(); personalPage = null;
    const generation = ++renderGeneration;
    const normalizedHash = canonicalHash(windowLike.location.hash);
    if (windowLike.location.hash !== normalizedHash) { windowLike.location.hash = normalizedHash; return; }
    const route = resolveRoute(windowLike.location.hash);
    if (!auth.getState().ready) {
      root.innerHTML = renderAppShell(renderPageStatus('正在确认登录状态…', { busy: true }), { route: 'login' });
      void auth.refresh().then(() => { if (generation === renderGeneration) renderRoute(); }).catch(() => {
        if (generation !== renderGeneration) return;
        root.innerHTML = renderAppShell(renderPageStatus('网络连接失败，无法确认登录状态。', { error: true, action: { name: 'retry-auth', label: '重试' } }), { route: 'login' });
        root.querySelector("[data-action='retry-auth']")?.addEventListener('click', renderRoute);
      });
      return;
    }
    const guarded = auth.guard(windowLike.location.hash);
    if (guarded !== windowLike.location.hash) { windowLike.location.hash = guarded; renderRoute(); return; }
    if (ACCOUNT_ROUTES.includes(route)) { renderAccountRoute(route, generation); return; }
    if (PERSONAL_ROUTES.includes(route)) { renderPersonalRoute(route, generation); return; }
    if (['cards', 'grammar-list', 'meaning-practice', 'connection-practice', 'comprehensive'].includes(route) && !preferences()) {
      root.innerHTML = renderPageStatus('正在加载个人设置…', { busy: true });
      void auth.loadPreferences().then(loaded => {
        if (generation === renderGeneration && loaded) renderRoute();
      }).catch(error => {
        if (generation !== renderGeneration || handleAccountError(error, generation)) return;
        root.innerHTML = renderPageStatus('个人设置加载失败，请重试。', { error: true, action: { name: 'retry-preferences', label: '重试' } });
        root.querySelector("[data-action='retry-preferences']")?.addEventListener('click', renderRoute);
      });
      return;
    }
    if (route === "cards") { void renderCards(generation); return; }
    if (route === 'grammar-list') {
      root.innerHTML = renderPageStatus('正在加载语法列表…', { busy: true });
      void getDeck().then(deck => {
        if (generation !== renderGeneration) return;
        const book = selectedBook(deck);
        if (!book) { root.innerHTML = renderPageStatus('当前教材暂无可学习语法。', { action: { name: 'exit', label: '返回首页' } }); root.querySelector('[data-action="exit"]')?.addEventListener('click', () => routeTo('learning')); return; }
        grammarLibraryView = mountGrammarLibrary(root, {
          title: book.title ?? book.display, bookTitle: book.display, cards: filterAuxiliaryDeck(deck, book.display, []).cards, api: grammarLibraryApi,
          preferences, stopAudio: () => player.stop(), onExit: () => routeTo('learning'),
          onError: error => handleAccountError(error, generation),
          bindDetails: () => { bindAudioEvents(root, player, preferences()); void favorites.bind(); bindStudyPanelEvents(root, { onPanelChange }); }
        });
      }).catch(error => {
        if (generation !== renderGeneration || handleAccountError(error, generation)) return;
        root.innerHTML = renderPageStatus('语法列表加载失败，请重试。', { error: true, action: { name: 'retry-library', label: '重新加载' } });
        root.querySelector('[data-action="retry-library"]')?.addEventListener('click', renderRoute);
      });
      return;
    }
    if (route === "comprehensive") {
      root.innerHTML = renderPageStatus('正在加载综合学习…', { busy: true });
      void (async () => {
        try {
          const [deck, connections] = await Promise.all([getDeck(), loadConnections()]);
          if (generation !== renderGeneration) return;
          const bookTitle = selectedBook(deck)?.display;
          if (!bookTitle || !practiceProgress?.startComprehensive) throw new Error('综合学习服务不可用');
          const startNewBatch = !comprehensiveResumeOnly;
          comprehensiveResumeOnly = false;
          await mountComprehensive({ root, deck, connections, bookTitle, progress: practiceProgress, preferences,
            startNewBatch,
            onReload: () => { comprehensiveResumeOnly = true; deckPromise = null; grammarDeck = null; connectionPromise = null; player.stop(); return renderRoute(); },
            onComplete: () => { void player.completion?.(preferences()); },
            onAnswerFeedback: correct => { void player.feedback?.(correct, preferences()); },
            onPresent: (card, kind) => { player.stop(); autoplayCard(card, { example: false, forceTitle: kind === 'meaning' || kind === 'card' }); },
            bindCard: () => { bindAudioEvents(root, player, preferences()); void favorites.bind(); bindStudyPanelEvents(root, { onPanelChange }); },
            onExit: () => routeTo('learning'), onError: error => handleAccountError(error, generation),
            active: () => generation === renderGeneration });
        } catch (error) {
          if (generation !== renderGeneration || handleAccountError(error, generation)) return;
          root.innerHTML = renderPageStatus('综合学习加载失败，请返回首页重试。', { action: { name: 'exit', label: '返回学习首页' } });
          root.querySelector('[data-action="exit"]')?.addEventListener('click', () => routeTo('learning'));
        }
      })();
      return;
    }
    if (route === "meaning-practice") { renderMeaningPractice(generation); return; }
    if (route === "connection-practice") { void renderConnectionPracticeRoute(generation); return; }
    if (route === "rewards") { void renderPuzzleRoute(generation); return; }
    if (route === "learning") { void renderLearningRoute(generation); return; }
    const content = renderPlaceholderPage({ title: "页面不存在", description: "请返回学习首页。" });
    root.innerHTML = renderAppShell(content, { route }); bindCommon();
  }

  const onKey = event => { if (resolveRoute(windowLike.location.hash) !== "cards" || !grammarDeck || !preferences() || event.target?.closest?.("[data-role='study-panel']")) return; const filtered = auxiliaryDeck(grammarDeck); if (event.key === "ArrowLeft") navigateCard(filtered, -1); if (event.key === "ArrowRight") navigateCard(filtered, 1); };
  auth.subscribePreferences?.((_preferences, source) => {
    player.stop();
    if (source !== 'invalidated' && ['cards', 'meaning-practice', 'connection-practice', 'comprehensive'].includes(resolveRoute(windowLike.location.hash))) repaintPreferences?.();
  });
  return { start() {
    windowLike.addEventListener('focus', () => {
      const previous = auth.getState().user;
      void auth.refresh().then(refreshed => {
        if (!refreshed || refreshed !== auth.getState()) return;
        const current = auth.getState().user;
        if (previous?.id !== current?.id || previous?.status !== current?.status || previous?.email_verified_at !== current?.email_verified_at || auth.guard(windowLike.location.hash) !== windowLike.location.hash) { clearAccountCache(); renderRoute(); }
        else if (textbookApi && resolveRoute(windowLike.location.hash) === 'learning' && !textbookView) renderRoute();
        else if (['cards', 'meaning-practice', 'connection-practice', 'comprehensive'].includes(resolveRoute(windowLike.location.hash)) && !preferences()) renderRoute();
      }).catch(() => {});
    });
    windowLike.addEventListener("hashchange", renderRoute); windowLike.addEventListener("keydown", onKey); windowLike.addEventListener("pagehide", () => { textbookView?.dispose(); player.dispose(); });
    if (!windowLike.location.hash) windowLike.location.hash = '#/learning'; renderRoute();
  }, renderRoute, scope, authSession: auth };
}

if (typeof document !== "undefined") {
  if (new URLSearchParams(window.location.search).has('textbook-preview')) mountTextbookPreview(document.querySelector('#app'), { onClose: () => { window.location.href = './index.html#/learning'; } });
  else createAppController({ deferWrongAnswers: true, root: document.querySelector("#app"), practiceProgress: createPracticeProgressClient(), textbookApi: createTextbookApi() }).start();
}
