import { resolveCardSwipe as resolveSwipe } from './navigation.js';

export function bindMeaningCardNavigation(root, onNavigate, { selector = '[data-role="meaning-swipe-card"]' } = {}) {
  const card = root.querySelector(selector);
  if (!card) return;
  let start = null, suppressClickUntil = 0;
  card.addEventListener('pointerdown', event => {
    start = event.target.closest?.('[data-role="study-panel"], [data-role="grammar-audio"], [data-role="practice-reading-audio"], [data-role="example-audio"]') ? null : { x: event.clientX, y: event.clientY, id: event.pointerId };
  });
  card.addEventListener('pointercancel', () => { start = null; });
  card.addEventListener('pointerup', event => {
    const origin = start; start = null;
    if (!origin || origin.id !== event.pointerId) return;
    const dx = event.clientX - origin.x, dy = event.clientY - origin.y;
    if (Math.abs(dx) <= Math.abs(dy) * 1.25) return;
    const direction = resolveSwipe(dx);
    if (!direction) return;
    suppressClickUntil = Date.now() + 400;
    onNavigate(direction);
  });
  card.addEventListener('click', event => {
    if (Date.now() < suppressClickUntil) { event.preventDefault(); event.stopPropagation(); }
  }, true);
  card.addEventListener('keydown', event => {
    if (event.target !== card || !['ArrowLeft', 'ArrowRight'].includes(event.key)) return;
    event.preventDefault(); onNavigate(event.key === 'ArrowLeft' ? -1 : 1);
    root.querySelector(selector)?.focus?.({ preventScroll: true });
  });
}
