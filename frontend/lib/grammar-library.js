import { renderGrammarList, grammarListItems, collectGrammarCards, grammarDetailCards } from '../components/grammar-list.js';
import { renderGrammarCard } from '../components/grammar-card.js';
import { renderCardStage, renderPageStatus } from '../components/page-shell.js';
import { resolveCardSwipe } from './navigation.js';

export async function ensureGrammarLibraryStyles(documentLike = globalThis.document) {
  const href = new URL('../styles/grammar-library.css?v=20261110-style-recovery', import.meta.url).href;
  if ([...documentLike.querySelectorAll('link[rel="stylesheet"]')].some(link => link.href.split('?')[0] === href.split('?')[0] && link.sheet)) return;
  const link = documentLike.createElement('link');
  link.rel = 'stylesheet'; link.href = href;
  await new Promise((resolve, reject) => {
    link.onload = resolve;
    link.onerror = () => { link.remove(); reject(new Error('语法列表样式加载失败')); };
    documentLike.head.append(link);
  });
}

export function mountGrammarLibrary(root, { title, bookTitle = title, cards, api, preferences, bindDetails, stopAudio = () => {}, onExit, onError = () => false }) {
  cards = collectGrammarCards(cards);
  let disposed = false, states = new Map(), tab = 'learned', sorted = false, detail = null, scroll = 0, message = '';
  const revealed = new Set(), pending = new Set();
  const captureScroll = () => root.querySelector('.grammar-library__rows')?.scrollTop ?? 0;
  async function toggleFavorite(id) {
    if (pending.has(id)) return;
    const next = !states.get(id)?.favorite;
    pending.add(id); if (!detail) scroll = captureScroll(); paint();
    try {
      const saved = await api.favorite(id, next);
      if (disposed) return;
      states.set(id, { ...states.get(id), favorite: saved.favorite });
      message = '';
    } catch (error) {
      if (disposed || onError(error)) return;
      message = '收藏保存失败，请重试。';
    } finally { pending.delete(id); if (!disposed) paint(); }
  }
  function move(direction) {
    if (!detail) return;
    const next = detail.index + direction;
    if (next < 0 || next >= detail.cards.length) return;
    stopAudio(); detail.index = next; message = ''; paint();
  }
  function paint() {
    if (disposed) return;
    if (detail) {
      const card = detail.cards[detail.index], parentId = card.parent_id, favorite = states.get(parentId)?.favorite;
      const markup = renderGrammarCard(card, preferences(), {favorite:{selected:favorite,pending:pending.has(parentId),owner:'library'}});
      root.innerHTML = `<div class="app-shell app-shell--card-browser grammar-library-detail"><header class="grammar-library-detail__header"><button type="button" data-library-return aria-label="返回语法列表">‹</button><span>${detail.index + 1} / ${detail.cards.length}</span><span class="grammar-library-detail__header-spacer" aria-hidden="true"></span></header>${renderCardStage(markup, { neighbors: detail.cards.length > 1 })}<footer class="grammar-library-detail__footer"><span role="status">${message}</span></footer></div>`;
      root.querySelector('[data-library-return]').addEventListener('click', () => { stopAudio(); detail = null; message = ''; paint(); });
      root.querySelector('[data-role="grammar-favorite"]').addEventListener('click', event => {event.stopPropagation();void toggleFavorite(parentId);});
      const stage = root.querySelector('.card-stage'); let start = null;
      stage.tabIndex = 0; stage.setAttribute('aria-label', '语法详情，可左右滑动切换');
      stage.addEventListener('pointerdown', e => { start = e.target.closest('button,a,input,[data-role="study-panel"]') ? null : { x: e.clientX, y: e.clientY, id: e.pointerId }; });
      stage.addEventListener('pointercancel', () => { start = null; });
      stage.addEventListener('pointerup', e => {
        const origin = start; start = null;
        if (!origin || origin.id !== e.pointerId || Math.abs(e.clientX - origin.x) <= Math.abs(e.clientY - origin.y) * 1.4) return;
        const direction = resolveCardSwipe(e.clientX - origin.x); if (direction) move(direction);
      });
      stage.addEventListener('keydown', e => { if (e.target.closest('[data-role="study-panel"],button')) return; if (['ArrowLeft', 'ArrowRight'].includes(e.key)) { e.preventDefault(); move(e.key === 'ArrowRight' ? 1 : -1); } });
      bindDetails(); return;
    }
    root.innerHTML = renderGrammarList({ title, cards, states, tab, sorted, revealed, pending, message });
    root.querySelector('[data-library-back]').addEventListener('click', onExit);
    root.querySelectorAll('[data-library-tab]').forEach(button => {
      button.addEventListener('click', () => { tab = button.dataset.libraryTab; scroll = 0; message = ''; paint(); });
      button.addEventListener('keydown', event => {
        if (!['ArrowLeft', 'ArrowRight'].includes(event.key)) return;
        event.preventDefault(); const tabs = ['learned', 'unlearned', 'favorite'];
        tab = tabs[(tabs.indexOf(tab) + (event.key === 'ArrowRight' ? 1 : 2)) % tabs.length];
        scroll = 0; message = ''; paint(); root.querySelector(`[data-library-tab="${tab}"]`).focus();
      });
    });
    root.querySelector('[data-library-sort]').addEventListener('click', () => { sorted = !sorted; scroll = 0; paint(); });
    root.querySelectorAll('[data-library-reveal]').forEach(button => button.addEventListener('click', () => { scroll = captureScroll(); const id = button.dataset.libraryReveal; revealed.has(id) ? revealed.delete(id) : revealed.add(id); paint(); root.querySelector(`[data-library-reveal="${id}"]`)?.focus({ preventScroll: true }); }));
    root.querySelectorAll('[data-library-favorite]').forEach(button => button.addEventListener('click', () => void toggleFavorite(button.dataset.libraryFavorite)));
    root.querySelectorAll('[data-library-detail]').forEach(button => button.addEventListener('click', () => {
      scroll = captureScroll(); const ordered = grammarListItems(cards, states, tab, sorted);
      const expanded = grammarDetailCards(ordered);
      detail = { cards: expanded, index: expanded.findIndex(card => card.parent_id === button.dataset.libraryDetail) }; message = ''; paint();
    }));
    root.querySelector('.grammar-library__rows').scrollTop = scroll;
  }
  async function load() {
    root.innerHTML = renderPageStatus('正在加载语法列表…', { busy: true });
    try {
      const [data] = await Promise.all([api.list(bookTitle), ensureGrammarLibraryStyles(root.ownerDocument)]);
      if (disposed) return;
      states = new Map(data.items.map(item => [item.card_id, item]));
      // Missing/unavailable cards in the state response must not appear as unlearned.
      cards = cards.filter(card => states.has(card.id));
      paint();
    } catch (error) {
      if (disposed || onError(error)) return;
      root.innerHTML = renderPageStatus('语法列表加载失败，请重试。', { error: true, action: { name: 'retry-library', label: '重新加载' } });
      root.querySelector('[data-action="retry-library"]').addEventListener('click', () => void load());
    }
  }
  void load();
  return { dispose() { disposed = true; stopAudio(); } };
}
