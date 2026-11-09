const PRACTICE_LEVELS = new Set(["N1", "N2", "N3", "N4", "N5"]);

export function normalizeMeaning(value) {
  return typeof value === "string" ? value.trim().replace(/\s+/gu, " ") : "";
}

function questionIdentity(card) {
  const cardId = card.parent_id ?? card.id;
  const usageIndex = Number.isInteger(card.usage_index) ? card.usage_index : 0;
  return { cardId, usageIndex, id: `${cardId}::${usageIndex}` };
}

function firstUsage(card) {
  return Array.isArray(card?.content?.usages) ? card.content.usages[0] : null;
}

function shuffled(values, random) {
  const result = [...values];
  for (let index = result.length - 1; index > 0; index -= 1) {
    const target = Math.floor(random() * (index + 1));
    [result[index], result[target]] = [result[target], result[index]];
  }
  return result;
}

function uniqueCandidates(cards, excludedId, correctMeaning) {
  const seen = new Set([normalizeMeaning(correctMeaning)]);
  const candidates = [];
  for (const card of cards) {
    const identity = questionIdentity(card);
    const meaning = firstUsage(card)?.meaning;
    const normalized = normalizeMeaning(meaning);
    if (identity.id === excludedId || !normalized || seen.has(normalized)) continue;
    seen.add(normalized);
    candidates.push({ identity, meaning });
  }
  return candidates;
}

export function buildPracticeDeck(cards, level, { random = Math.random, allLevels = false, questionCards = null } = {}) {
  if (!allLevels && !PRACTICE_LEVELS.has(level)) {
    throw new RangeError(`Unsupported practice level: ${level}`);
  }

  const sourceCards = Array.isArray(cards) ? cards : [];
  const selected = questionCards ?? (allLevels ? sourceCards : sourceCards.filter((card) => card?.source?.level === level));
  const otherLevels = sourceCards.filter((card) => {
    const candidateLevel = card?.source?.level;
    return questionCards ? !selected.includes(card) : !allLevels && candidateLevel !== level && PRACTICE_LEVELS.has(candidateLevel);
  });
  const questions = [];
  const skipped = [];

  for (const card of selected) {
    const identity = questionIdentity(card);
    const grammar = card?.content?.grammar;
    const correctMeaning = firstUsage(card)?.meaning;
    if (typeof grammar !== "string" || !grammar.trim()) {
      skipped.push({ id: identity.id, reason: "empty_grammar" });
      continue;
    }
    if (!normalizeMeaning(correctMeaning)) {
      skipped.push({ id: identity.id, reason: "empty_meaning" });
      continue;
    }

    const sameLevel = shuffled(uniqueCandidates(selected, identity.id, correctMeaning), random);
    const used = new Set(sameLevel.map((candidate) => normalizeMeaning(candidate.meaning)));
    const crossLevel = shuffled(
      uniqueCandidates(otherLevels, identity.id, correctMeaning).filter(
        (candidate) => !used.has(normalizeMeaning(candidate.meaning))
      ),
      random
    );
    const distractors = [...sameLevel, ...crossLevel].slice(0, 3);
    if (distractors.length < 3) {
      skipped.push({ id: identity.id, reason: "insufficient_unique_meanings" });
      continue;
    }

    const optionValues = [
      { id: `${identity.id}:correct`, text: correctMeaning },
      ...distractors.map((candidate, index) => ({
        id: `${identity.id}:distractor:${index + 1}`,
        text: candidate.meaning
      }))
    ];
    questions.push(Object.freeze({
      ...identity,
      card,
      grammar,
      reading: card.content.reading ?? null,
      correctMeaning,
      correctOptionId: `${identity.id}:correct`,
      options: Object.freeze(shuffled(optionValues, random).map(Object.freeze))
    }));
  }

  return Object.freeze({
    level,
    questions: Object.freeze(questions),
    skipped: Object.freeze(skipped.map(Object.freeze))
  });
}
