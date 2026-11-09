import test from "node:test";
import assert from "node:assert/strict";

import {
  answerCurrentQuestion,
  createPracticeSession,
  restartPracticeSession,
  resumeCurrentQuestion
} from "../lib/meaning-practice-session.js";

function question(id) {
  return Object.freeze({
    id,
    cardId: id,
    usageIndex: 0,
    correctOptionId: `${id}:correct`,
    options: Object.freeze([
      Object.freeze({ id: `${id}:correct`, text: "正确" }),
      Object.freeze({ id: `${id}:wrong:1`, text: "错误一" }),
      Object.freeze({ id: `${id}:wrong:2`, text: "错误二" }),
      Object.freeze({ id: `${id}:wrong:3`, text: "错误三" })
    ])
  });
}

const deck = Object.freeze({
  level: "N2",
  questions: Object.freeze([question("a::0"), question("b::0")]),
  skipped: Object.freeze([])
});

test("starts on the first fixed question with zero completed progress", () => {
  const session = createPracticeSession(deck);
  assert.equal(session.phase, "question");
  assert.equal(session.currentIndex, 0);
  assert.equal(session.attemptCount, 0);
  assert.equal(session.hadWrongAnswer, false);
  assert.deepEqual(session.completedQuestionIds, []);
});

test("first-attempt correct completes the question and advances automatically", () => {
  const start = createPracticeSession(deck);
  const next = answerCurrentQuestion(start, "a::0:correct");
  assert.equal(next.phase, "question");
  assert.equal(next.currentIndex, 1);
  assert.deepEqual(next.completedQuestionIds, ["a::0"]);
  assert.equal(next.attemptCount, 0);
});

test("wrong answers one through three stay on the same fixed options and remain clickable", () => {
  const start = createPracticeSession(deck);
  const once = answerCurrentQuestion(start, "a::0:wrong:1");
  const twice = answerCurrentQuestion(once, "a::0:wrong:1");
  const thrice = answerCurrentQuestion(twice, "a::0:wrong:2");
  assert.equal(thrice.phase, "question");
  assert.equal(thrice.currentIndex, 0);
  assert.equal(thrice.attemptCount, 3);
  assert.equal(thrice.hadWrongAnswer, true);
  assert.equal(thrice.selectedOptionId, "a::0:wrong:2");
  assert.strictEqual(thrice.currentOptions, start.currentOptions);
});

test("a new wrong selection replaces the previous option marker", () => {
  const once = answerCurrentQuestion(createPracticeSession(deck), "a::0:wrong:1");
  const twice = answerCurrentQuestion(once, "a::0:wrong:2");
  assert.equal(once.selectedOptionId, "a::0:wrong:1");
  assert.equal(twice.selectedOptionId, "a::0:wrong:2");
});

test("correct after any wrong answer opens review without completing the question", () => {
  const wrong = answerCurrentQuestion(createPracticeSession(deck), "a::0:wrong:1");
  const correct = answerCurrentQuestion(wrong, "a::0:correct");
  assert.equal(correct.phase, "review");
  assert.equal(correct.currentIndex, 0);
  assert.deepEqual(correct.completedQuestionIds, []);
});

test("the fourth answer opens review whether it is wrong or correct", () => {
  let wrongFourth = createPracticeSession(deck);
  for (let index = 0; index < 4; index += 1) {
    wrongFourth = answerCurrentQuestion(wrongFourth, "a::0:wrong:1");
  }
  assert.equal(wrongFourth.phase, "review");

  let correctFourth = createPracticeSession(deck);
  for (let index = 0; index < 3; index += 1) {
    correctFourth = answerCurrentQuestion(correctFourth, "a::0:wrong:1");
  }
  correctFourth = answerCurrentQuestion(correctFourth, "a::0:correct");
  assert.equal(correctFourth.phase, "review");
});

test("continuing after review resets attempts, keeps the question, and reshuffles options", () => {
  const start = createPracticeSession(deck);
  const review = answerCurrentQuestion(
    answerCurrentQuestion(start, "a::0:wrong:1"),
    "a::0:correct"
  );
  const resumed = resumeCurrentQuestion(review, { random: () => 0 });
  assert.equal(resumed.phase, "question");
  assert.equal(resumed.currentIndex, 0);
  assert.equal(resumed.attemptCount, 0);
  assert.equal(resumed.hadWrongAnswer, false);
  assert.equal(resumed.selectedOptionId, null);
  assert.notDeepEqual(resumed.currentOptions, start.currentOptions);
  assert.deepEqual(
    new Set(resumed.currentOptions.map((option) => option.id)),
    new Set(start.currentOptions.map((option) => option.id))
  );
});

test("only passing every fixed question enters completion", () => {
  let session = createPracticeSession(deck);
  session = answerCurrentQuestion(session, "a::0:correct");
  session = answerCurrentQuestion(session, "b::0:correct");
  assert.equal(session.phase, "complete");
  assert.deepEqual(session.completedQuestionIds, ["a::0", "b::0"]);
});

test("invalid, duplicate-pending, and non-question answers do not transition", () => {
  const start = createPracticeSession(deck);
  assert.strictEqual(answerCurrentQuestion(start, "missing"), start);
  assert.strictEqual(answerCurrentQuestion({ ...start, isAnswerPending: true }, "a::0:correct").currentIndex, 0);
  const review = answerCurrentQuestion(answerCurrentQuestion(start, "a::0:wrong:1"), "a::0:correct");
  assert.strictEqual(answerCurrentQuestion(review, "a::0:correct"), review);
});

test("restart clears all progress while retaining the fixed deck", () => {
  const progressed = answerCurrentQuestion(createPracticeSession(deck), "a::0:correct");
  const restarted = restartPracticeSession(progressed);
  assert.equal(restarted.currentIndex, 0);
  assert.deepEqual(restarted.completedQuestionIds, []);
  assert.strictEqual(restarted.questions, progressed.questions);
});
