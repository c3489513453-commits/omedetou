function freezeSession(state) {
  return Object.freeze({
    ...state,
    completedQuestionIds: Object.freeze([...state.completedQuestionIds])
  });
}

function shuffled(values, random) {
  const result = [...values];
  for (let index = result.length - 1; index > 0; index -= 1) {
    const target = Math.floor(random() * (index + 1));
    [result[index], result[target]] = [result[target], result[index]];
  }
  return Object.freeze(result);
}

export function createPracticeSession(deck) {
  if (!deck?.questions?.length) {
    throw new TypeError("practice deck must contain at least one question");
  }
  return freezeSession({
    level: deck.level,
    questions: deck.questions,
    skipped: deck.skipped ?? Object.freeze([]),
    currentIndex: 0,
    completedQuestionIds: [],
    phase: "question",
    attemptCount: 0,
    hadWrongAnswer: false,
    currentOptions: deck.questions[0].options,
    selectedOptionId: null,
    feedback: null,
    isAnswerPending: false
  });
}

function advanceAfterCompletion(session, question) {
  const completedQuestionIds = [...session.completedQuestionIds, question.id];
  const nextIndex = session.currentIndex + 1;
  if (nextIndex >= session.questions.length) {
    return freezeSession({
      ...session,
      completedQuestionIds,
      phase: "complete",
      feedback: "correct",
      attemptCount: 0,
      hadWrongAnswer: false,
      isAnswerPending: false
    });
  }
  return freezeSession({
    ...session,
    completedQuestionIds,
    currentIndex: nextIndex,
      currentOptions: session.questions[nextIndex].options,
      selectedOptionId: null,
    phase: "question",
    attemptCount: 0,
    hadWrongAnswer: false,
    feedback: null,
    isAnswerPending: false
  });
}

export function answerCurrentQuestion(session, optionId) {
  if (session?.phase !== "question" || session.isAnswerPending) return session;
  const question = session.questions[session.currentIndex];
  if (!session.currentOptions.some((option) => option.id === optionId)) return session;

  const attemptCount = session.attemptCount + 1;
  const isCorrect = optionId === question.correctOptionId;
  if (isCorrect && !session.hadWrongAnswer && attemptCount === 1) {
    return advanceAfterCompletion(session, question);
  }

  const hadWrongAnswer = session.hadWrongAnswer || !isCorrect;
  if (isCorrect || attemptCount >= 4) {
    return freezeSession({
      ...session,
      phase: "review",
      attemptCount,
      hadWrongAnswer,
      feedback: isCorrect ? "correct_review_required" : "review_required",
      selectedOptionId: optionId,
      isAnswerPending: false
    });
  }

  return freezeSession({
    ...session,
    attemptCount,
    hadWrongAnswer: true,
    feedback: "wrong",
    selectedOptionId: optionId,
    isAnswerPending: false
  });
}

export function resumeCurrentQuestion(session, { random = Math.random } = {}) {
  if (session?.phase !== "review") return session;
  const question = session.questions[session.currentIndex];
  return freezeSession({
    ...session,
    phase: "question",
    attemptCount: 0,
    hadWrongAnswer: false,
    currentOptions: shuffled(question.options, random),
    selectedOptionId: null,
    feedback: null,
    isAnswerPending: false
  });
}

export function restartPracticeSession(session) {
  return createPracticeSession({
    level: session.level,
    questions: session.questions,
    skipped: session.skipped
  });
}
