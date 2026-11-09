export const VALID_LEVELS = Object.freeze(["N1", "N2", "N3", "N4", "N5"]);
export const DEFAULT_LEVEL = "N3";
export const LEARNING_LEVEL_KEY = "omedetou.learning.level";
export const BOOK_LEVELS_KEY = 'omedetou.learning.book-levels';
export const CURRENT_BOOK_KEY = 'omedetou.learning.current-book';

export function createLearningScope({ storage = globalThis.localStorage } = {}) {
  let level = DEFAULT_LEVEL;
  const listeners = new Set();
  const bookLevels = new Map();
  let currentBook = null;
  let currentOwner = null;
  try {
    const saved = storage?.getItem(LEARNING_LEVEL_KEY);
    if (VALID_LEVELS.includes(saved)) level = saved;
  } catch {}

  function selectOwner(owner) {
    const key = owner == null ? null : String(owner);
    if (key === currentOwner) return;
    currentOwner = key;
    currentBook = null;
    if (!key) return;
    try {
      const saved = JSON.parse(storage?.getItem(CURRENT_BOOK_KEY) ?? '{}');
      currentBook = typeof saved?.[key] === 'string' ? saved[key] : null;
    } catch {}
  }
  try {
    const saved = JSON.parse(storage?.getItem(BOOK_LEVELS_KEY) ?? '{}');
    for (const [book, values] of Object.entries(saved ?? {})) {
      if (Array.isArray(values)) bookLevels.set(book, VALID_LEVELS.filter(level => values.includes(level)));
    }
  } catch {}

  return {
    getLevel: () => level,
    getCurrentBook(owner, books = []) {
      selectOwner(owner);
      const available = books.map(book => typeof book === 'string' ? book : book.display);
      return available.includes(currentBook) ? currentBook : available[0] ?? null;
    },
    setCurrentBook(owner, book) {
      selectOwner(owner);
      if (!currentOwner || typeof book !== 'string' || !book.trim()) throw new TypeError('Unsupported textbook selection');
      currentBook = book;
      try {
        const saved = JSON.parse(storage?.getItem(CURRENT_BOOK_KEY) ?? '{}');
        storage?.setItem(CURRENT_BOOK_KEY, JSON.stringify({ ...(saved && typeof saved === 'object' && !Array.isArray(saved) ? saved : {}), [currentOwner]: book }));
      } catch {}
    },
    getBookLevels: book => [...(bookLevels.get(book) ?? [])],
    setBookLevels(book, values) {
      if (!Array.isArray(values) || values.some(value => !VALID_LEVELS.includes(value))) throw new TypeError('Unsupported textbook levels');
      bookLevels.set(book, VALID_LEVELS.filter(level => values.includes(level)));
      try { storage?.setItem(BOOK_LEVELS_KEY, JSON.stringify(Object.fromEntries(bookLevels))); } catch {}
    },
    setLevel(next) {
      if (!VALID_LEVELS.includes(next)) throw new TypeError(`Unsupported learning level: ${next}`);
      level = next;
      try { storage?.setItem(LEARNING_LEVEL_KEY, next); } catch {}
      listeners.forEach(listener => listener(next));
    },
    subscribe(listener) {
      listeners.add(listener);
      return () => listeners.delete(listener);
    }
  };
}
