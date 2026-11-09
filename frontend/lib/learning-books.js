const LEVELS = ["N1", "N2", "N3", "N4", "N5"];
export const bookTitleForCard = card => card.source?.book_title?.trim() || card.source?.display?.trim() || null;

export function filterAuxiliaryDeck(deck, bookTitle, selectedLevels = []) {
  return Object.freeze({ ...deck, cards: Object.freeze(deck.cards.filter(card =>
    bookTitleForCard(card) === bookTitle &&
    (!selectedLevels.length || !card.source?.level || selectedLevels.includes(card.source.level))
  )) });
}

export function collectLearningBooks(deck) {
  const groups = new Map();
  for (const card of deck?.cards ?? []) {
    const display = bookTitleForCard(card);
    if (!display) continue;
    if (!groups.has(display)) groups.set(display, { display, cardIds: new Set(), levels: new Set() });
    const group = groups.get(display);
    group.cardIds.add(card.parent_id ?? card.id);
    if (LEVELS.includes(card.source?.level)) group.levels.add(card.source.level);
  }
  return Object.freeze([...groups.values()].map(group => Object.freeze({
    display: group.display,
    total: group.cardIds.size,
    levels: Object.freeze(LEVELS.filter(level => group.levels.has(level)))
  })));
}
