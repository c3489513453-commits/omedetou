import { httpError } from "./http-error.js";

function requiredText(value, field) {
  if (typeof value !== "string" || !value.trim()) throw new TypeError(`${field} must contain text`);
  return value.trim();
}

function normalizeExercise(exercise) {
  const options = Array.isArray(exercise?.options) ? exercise.options.map((option, index) => Object.freeze({
    id: requiredText(option?.id, `options[${index}].id`),
    text: requiredText(option?.text, `options[${index}].text`)
  })) : [];
  if (options.length !== 4) throw new TypeError("connection exercise must contain four options");
  const correctOptionId = requiredText(exercise?.correct_option_id, "correct_option_id");
  if (!options.some(option => option.id === correctOptionId)) throw new TypeError("correct_option_id must reference an option");
  return Object.freeze({
    id: requiredText(exercise?.exercise_id, "exercise_id"),
    cardId: requiredText(exercise?.source?.card_id, "source.card_id"),
    grammar: requiredText(exercise?.grammar, "grammar"),
    connection: requiredText(exercise?.connection, "connection"),
    meaning: typeof exercise?.grammar_meaning_zh === "string" ? exercise.grammar_meaning_zh.trim() : "",
    usageIndex: exercise?.source?.usage_index ?? 0,
    originalSentence: exercise?.question?.original_sentence ?? "",
    grammarHighlights: Object.freeze((exercise?.question?.grammar_highlights ?? []).map(range => Object.freeze({ ...range }))),
    sentenceBefore: typeof exercise?.question?.sentence_before === "string" ? exercise.question.sentence_before : "",
    sentenceAfter: typeof exercise?.question?.sentence_after === "string" ? exercise.question.sentence_after : "",
    translation: typeof exercise?.question?.translation_zh === "string" ? exercise.question.translation_zh.trim() : "",
    options: Object.freeze(options),
    correctOptionId,
    explanation: requiredText(exercise?.explanation, "explanation")
  });
}

export function normalizeConnectionDocument(value) {
  if (value?.schema_version !== "1.0" || !Array.isArray(value.exercises)) {
    throw new TypeError("connection exercise response must use schema 1.0");
  }
  return Object.freeze({
    schema_version: "1.0",
    generated_at: typeof value.generated_at === "string" ? value.generated_at : null,
    exercises: Object.freeze(value.exercises.map(normalizeExercise))
  });
}

export async function loadConnectionExercises(fetchImpl = globalThis.fetch) {
  const response = await fetchImpl("/api/learning/connection-exercises", { headers: { accept: "application/json" } });
  if (!response.ok) throw await httpError(response, `connection exercise request failed: ${response.status}`);
  return normalizeConnectionDocument(await response.json());
}

export function filterConnectionsByLevel(documentData, grammarDeck, level) {
  const cardIds = new Set(grammarDeck.cards
    .filter(card => !card.source?.level || card.source.level === level)
    .map(card => card.parent_id ?? card.id));
  return Object.freeze(documentData.exercises.filter(exercise => cardIds.has(exercise.cardId)));
}


// Shuffle once when a practice session starts, never while rendering feedback.
export function shuffleConnectionOptions(exercise, random = Math.random) {
  const options = [...exercise.options];
  for (let index = options.length - 1; index > 0; index -= 1) {
    const target = Math.floor(random() * (index + 1));
    [options[index], options[target]] = [options[target], options[index]];
  }
  return Object.freeze({ ...exercise, options: Object.freeze(options) });
}
