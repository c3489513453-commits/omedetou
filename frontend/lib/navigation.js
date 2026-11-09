export function nextIndex(index, length, direction) {
  if (!Number.isInteger(length) || length <= 0) return 0;
  const step = direction < 0 ? -1 : 1;
  return (index + step + length) % length;
}

export function nextPanelIndex(index, length, direction) {
  if (!Number.isInteger(length) || length <= 0) return 0;
  const step = direction < 0 ? -1 : 1;
  return Math.max(0, Math.min(length - 1, index + step));
}

export function resolveSwipe(deltaX, threshold = 56) {
  if (Math.abs(deltaX) < threshold) return 0;
  return deltaX < 0 ? 1 : -1;
}

export function getPostNavigationEffect(focusAction = null) {
  return Object.freeze({
    focusAction,
    scrollTop: 0
  });
}

// Whole-card gestures follow the product's left-to-right reading direction.
export function resolveCardSwipe(deltaX, threshold = 56) {
  if (Math.abs(deltaX) < threshold) return 0;
  return deltaX > 0 ? 1 : -1;
}
