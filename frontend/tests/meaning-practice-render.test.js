import test from "node:test";
import assert from "node:assert/strict";

import {
  renderLevelSelection,
  renderMeaningComplete,
  renderMeaningHistoryReview,
  renderMeaningQuestion,
  renderMeaningReview,
  renderPracticeStatus
} from "../components/meaning-practice.js";

const card = {
  id: "card-a__usage_1",
  parent_id: "card-a",
  usage_index: 0,
  content: {
    grammar: "～ようになる",
    reading: "ようになる",
    variants: [],
    usages: [{
      meaning: "表示逐渐发生变化",
      connection: "动词辞书形",
      collocations: [],
      example: { ja: "日本語が話せるようになった。", reading: null, zh: "变得会说日语了。", highlights: [] },
      notes: "注意内容"
    }]
  },
  source: { display: "N2资料", level: "N2" },
  review: { status: "ready", issues: [] }
};

const question = {
  id: "card-a::0",
  cardId: "card-a",
  usageIndex: 0,
  card,
  grammar: "～ようになる",
  reading: "ようになる",
  correctOptionId: "correct",
  options: [
    { id: "correct", text: "表示逐渐发生变化" },
    { id: "wrong-1", text: "表示强烈命令" },
    { id: "wrong-2", text: "表示让步" },
    { id: "wrong-3", text: "表示传闻" }
  ]
};

function session(phase = "question") {
  return {
    level: "N2",
    questions: [question],
    currentIndex: 0,
    completedQuestionIds: [],
    phase,
    attemptCount: phase === "review" ? 2 : 0,
    hadWrongAnswer: phase === "review",
    currentOptions: question.options,
    feedback: null
  };
}

test("level selection always exposes N1 through N5 without fake cards", () => {
  const html = renderLevelSelection(["N1", "N2", "N3", "N4", "N5"]);
  for (const level of ["N1", "N2", "N3", "N4", "N5"]) {
    assert.match(html, new RegExp(`data-level="${level}"`));
  }
  assert.doesNotMatch(html, /data-card-id/);
});

test("question renders centered progress, neutral circular exit, title, reading, and four choices", () => {
  const html = renderMeaningQuestion(session());
  assert.doesNotMatch(html, />N2</);
  assert.match(html, /learning-progress__value[^>]*>0\/1</);
  assert.match(html, /top-bar__title-group/);
  assert.match(html, /～ようになる/);
  assert.match(html, /ようになる/);
  assert.equal((html.match(/data-option-id=/g) ?? []).length, 4);
  assert.doesNotMatch(html, /这个语法是什么意思/);
  assert.doesNotMatch(html, /动词辞书形|注意内容|日本語が話せる/);
  assert.match(html, /aria-label="暂无可用语法音频"[^>]*disabled/);
  assert.match(html, /data-icon="volume"/);
  assert.match(html, /aria-label="退出练习"/);
  assert.match(html, /class="icon-button"/);
  assert.match(html, /data-icon="exit"/);
  assert.match(html, /data-action="review-previous"[^>]*disabled/);
});

test("marks only the latest wrong option with a cross inside its capsule", () => {
  const wrong = { ...session(), hadWrongAnswer: true, selectedOptionId: "wrong-2", feedback: "wrong" };
  const html = renderMeaningQuestion(wrong);
  assert.match(html, /data-option-id="wrong-2"[^>]*class="[^"]*is-selected[^"]*is-wrong[^>]*>[\s\S]*?×/);
  assert.equal((html.match(/practice-option__mark/g) ?? []).length, 1);
  assert.doesNotMatch(html, /再想一想/);
  assert.match(html, /practice-example-hint[\s\S]*日本語が話せるようになった/);
});

test("reserves the hint space before an error but only reveals the example after one", () => {
  const initial = renderMeaningQuestion(session());
  const wrong = renderMeaningQuestion({ ...session(), hadWrongAnswer: true, selectedOptionId: "wrong-1", feedback: "wrong" });
  assert.match(initial, /practice-hint-slot/);
  assert.doesNotMatch(initial, /日本語が話せるようになった/);
  assert.match(wrong, /practice-hint-slot[\s\S]*practice-example-hint[\s\S]*日本語が話せるようになった/);
  assert.ok(wrong.indexOf("practice-hint-slot") < wrong.indexOf("practice-options"));
});

test("top right shows an icon-only completed-history action", () => {
  const nextQuestion = { ...question, id: "card-b::0", grammar: "～わけではない" };
  const progress = {
    ...session(),
    questions: [question, nextQuestion],
    currentIndex: 1,
    completedQuestionIds: [question.id]
  };
  const html = renderMeaningQuestion(progress);
  assert.match(html, /aria-label="回顾已完成语法" data-action="review-previous">/);
  assert.match(html, /data-icon="layers"/);
  assert.match(html, /learning-progress__value[^>]*>1\/2</);
});

test("marks a correct selected option with a check inside its capsule", () => {
  const correct = { ...session(), selectedOptionId: "correct", feedback: "correct" };
  const html = renderMeaningQuestion(correct);
  assert.match(html, /data-option-id="correct"[^>]*class="[^"]*is-selected[^"]*is-correct[^>]*>[\s\S]*?√/);
  assert.equal((html.match(/practice-option__mark/g) ?? []).length, 1);
});

test("question escapes published option text", () => {
  const unsafe = session();
  unsafe.currentOptions = [{ id: "x", text: "<img src=x onerror=alert(1)>" }];
  const html = renderMeaningQuestion(unsafe);
  assert.doesNotMatch(html, /<img/);
  assert.match(html, /&lt;img/);
});

test("review uses the shared detail header and concise continuation copy", () => {
  const html = renderMeaningReview(session("review"));
  assert.match(html, /data-role="grammar-card"/);
  assert.match(html, /动词辞书形/);
  assert.match(html, /日本語が話せるようになった/);
  assert.match(html, /data-role="top-bar"/);
  assert.match(html, /learning-progress__value[^>]*>0\/1</);
  assert.doesNotMatch(html, /复习知识卡/);
  assert.match(html, /class="grammar-level">N2</);
  assert.match(html, /aria-label="退出练习"/);
  assert.doesNotMatch(html, /继续练习这个语法/);
  assert.doesNotMatch(html, />下一题</);
});

test("history review shows the completed card and returns to the current practice", () => {
  const html = renderMeaningHistoryReview(session(), question);
  assert.match(html, /data-role="grammar-card"/);
  assert.match(html, /日本語が話せるようになった/);
  assert.match(html, /data-action="choose-level"/);
  assert.match(html, /aria-label="退出练习"/);
  assert.match(html, /data-role="top-bar"/);
  assert.match(html, /learning-progress__value[^>]*>0\/1</);
  assert.doesNotMatch(html, /复习知识卡/);
  assert.match(html, /class="grammar-level">N2</);
});

test("completion centers the Japanese message with a pink greeting and one home action", () => {
  const complete = { ...session("complete"), completedQuestionIds: ["card-a::0"], reward: { status: "awarded", acquired_count: 3 } };
  const html = renderMeaningComplete(complete);
  assert.match(html, /practice-complete--celebration/);
  assert.match(html, /練習は終わりました/);
  assert.match(html, /class="practice-complete__greeting"[^>]*>おめでどう</);
  assert.match(html, /data-action="choose-level"/);
  assert.match(html, />返回首页<\/button>/);
  assert.equal((html.match(/<button /g) ?? []).length, 1);
  assert.match(html, /practice-complete__fireworks/);
  assert.match(html, /practice-complete__support/);
  assert.match(html, /practice-complete__signature/);
  assert.ok(html.indexOf('</section>') < html.indexOf('<button '), 'home action belongs below the message group');
  assert.doesNotMatch(html, /今日の目標を達成/);
  assert.doesNotMatch(html, /获得一块拼图奖励|重新开始|N2|app-brand/);
});

test("status distinguishes retryable errors and empty content", () => {
  const error = renderPracticeStatus("加载失败", { error: true, retry: true });
  const empty = renderPracticeStatus("暂无可练习内容");
  assert.match(error, /role="alert"/);
  assert.match(error, /data-action="retry"/);
  assert.match(empty, /role="status"/);
});

test('practice title audio stays available when readings are hidden and explains master or zero-volume blocking', () => {
  const current = session();
  current.questions = [{ ...question, card: { ...card, audio: { title: { url: '/title.mp3' } } } }];
  const enabled = renderMeaningQuestion(current, { show_reading: false, sound_enabled: true, volume: 70 });
  assert.doesNotMatch(enabled, /class="practice-reading"/);
  assert.match(enabled, /data-role="practice-reading-audio"/); assert.match(enabled, /data-audio-url="\/title.mp3"/);
  assert.doesNotMatch(enabled.match(/<button[^>]*data-role="practice-reading-audio"[^>]*>/)[0], /disabled/);
  for (const preferences of [{ sound_enabled: false, volume: 70 }, { sound_enabled: true, volume: 0 }]) {
    const html = renderMeaningQuestion(current, preferences);
    const button = html.match(/<button[^>]*data-role="practice-reading-audio"[^>]*>/)[0];
    assert.match(button, /disabled/); assert.match(button, /声音已关闭|音量为零/);
  }
});

test('meaning question shares the card stage and splits prompt from option section', () => {
  const html = renderMeaningQuestion(session());
  assert.match(html, /app-shell--card-browser/);
  assert.match(html, /data-role="meaning-swipe-card"/);
  assert.match(html, /meaning-question-card__prompt/);
  assert.match(html, /meaning-question-card__answers/);
  assert.match(html, /data-icon="layers"/);
  assert.doesNotMatch(html, /暂无上一题|class="practice-previous"/);
});

test('long grammar and multiline options keep their complete text within the same two sections', () => {
  const value = session();
  const long = '～ということになる'.repeat(12);
  value.questions = [{ ...value.questions[0], grammar: long }];
  value.currentOptions = value.currentOptions.map(option => ({ ...option, text: '较长的教材释义。'.repeat(20) }));
  const html = renderMeaningQuestion(value);
  assert.ok(html.includes(long));
  assert.equal((html.match(/data-option-id=/g) ?? []).length, 4);
  assert.match(html, /meaning-question-card__answers/);
});
