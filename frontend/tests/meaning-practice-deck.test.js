import test from "node:test";
import assert from "node:assert/strict";

import { buildPracticeDeck, normalizeMeaning } from "../lib/meaning-practice-deck.js";

function card({ id, parentId = id, usageIndex = 0, level, grammar, meaning }) {
  return {
    id,
    parent_id: parentId,
    usage_index: usageIndex,
    content: { grammar, reading: `${grammar} reading`, usages: [{ meaning }] },
    source: { level }
  };
}

const cards = [
  card({ id: "a__usage_1", parentId: "a", level: "N2", grammar: "～a", meaning: " 正确   含义 " }),
  card({ id: "b", level: "N2", grammar: "～b", meaning: "同级一" }),
  card({ id: "c", level: "N2", grammar: "～c", meaning: "同级二" }),
  card({ id: "d", level: "N2", grammar: "～d", meaning: "同级三" }),
  card({ id: "e", level: "N1", grammar: "～e", meaning: "跨级" })
];

test("normalizes whitespace only for meaning identity", () => {
  assert.equal(normalizeMeaning("  表示   推测\n语气  "), "表示 推测 语气");
});

test('comprehensive questions include every category and preserve ungraded metadata', () => {
  const ungraded = card({ id: 'ungraded', level: null, grammar: '無級', meaning: '没有等级的含义' });
  const deck = buildPracticeDeck([...cards, ungraded], '教材', { allLevels: true });
  assert.equal(deck.questions.length, 6);
  assert.equal(deck.questions.find(q => q.cardId === 'ungraded').card.source.level, null);
});

test("builds selected-level questions with stable usage identity and original answer text", () => {
  const deck = buildPracticeDeck(cards, "N2", { random: () => 0 });
  const question = deck.questions.find((item) => item.id === "a::0");

  assert.equal(deck.level, "N2");
  assert.equal(deck.questions.length, 4);
  assert.equal(question.cardId, "a");
  assert.equal(question.usageIndex, 0);
  assert.equal(question.correctMeaning, " 正确   含义 ");
  assert.equal(question.options.length, 4);
  assert.equal(new Set(question.options.map((option) => normalizeMeaning(option.text))).size, 4);
});

test("prefers same-level distractors before cross-level meanings", () => {
  const deck = buildPracticeDeck(cards, "N2", { random: () => 0 });
  const question = deck.questions.find((item) => item.id === "a::0");
  assert.deepEqual(
    new Set(question.options.map((option) => normalizeMeaning(option.text))),
    new Set(["正确 含义", "同级一", "同级二", "同级三"])
  );
});

test("uses other levels only when the selected level has too few unique meanings", () => {
  const deck = buildPracticeDeck([cards[0], cards[1], cards[2], cards[4]], "N2", { random: () => 0 });
  const question = deck.questions.find((item) => item.id === "a::0");
  assert.equal(question.options.some((option) => option.text === "跨级"), true);
});

test("does not use cards with a missing or illegal level as distractors", () => {
  const input = [
    card({ id: "a", level: "N2", grammar: "～a", meaning: "正确" }),
    card({ id: "b", level: "N2", grammar: "～b", meaning: "同级" }),
    card({ id: "blank", level: null, grammar: "～c", meaning: "无等级" }),
    card({ id: "illegal", level: "N0", grammar: "～d", meaning: "非法等级" })
  ];
  const deck = buildPracticeDeck(input, "N2", { random: () => 0 });
  assert.equal(deck.questions.length, 0);
  assert.deepEqual(deck.skipped.map((item) => item.reason), [
    "insufficient_unique_meanings",
    "insufficient_unique_meanings"
  ]);
});

test("skips malformed and unanswerable questions with observable reasons", () => {
  const input = [
    card({ id: "a", level: "N2", grammar: "～a", meaning: "唯一" }),
    card({ id: "blank-title", level: "N2", grammar: " ", meaning: "二" }),
    card({ id: "blank-meaning", level: "N2", grammar: "～c", meaning: " " }),
    card({ id: "duplicate", level: "N1", grammar: "～d", meaning: " 唯一 " })
  ];
  const deck = buildPracticeDeck(input, "N2", { random: () => 0 });

  assert.equal(deck.questions.length, 0);
  assert.deepEqual(
    deck.skipped.map((item) => item.reason).sort(),
    ["empty_grammar", "empty_meaning", "insufficient_unique_meanings"]
  );
});

test("rejects unsupported levels", () => {
  assert.throws(() => buildPracticeDeck(cards, "N0"), /Unsupported practice level/);
});


test('same textbook grammar combines usages once and never supplies its own meanings as distractors',()=>{
 const first=card({id:'a0',parentId:'a',usageIndex:0,level:'N2',grammar:'～ている',meaning:'动作正在进行'});
 const second=card({id:'a1',parentId:'a',usageIndex:1,level:'N2',grammar:'～ている',meaning:'结果状态持续'});
 const another=card({id:'aa',level:'N2',grammar:' ている ',meaning:'反复的动作'});
 const distractors=['b','c','d'].map(id=>card({id,level:'N2',grammar:id,meaning:'其它含义'+id}));
 const deck=buildPracticeDeck([first,second,another,...distractors],'N2',{random:()=>0});
 assert.equal(deck.questions.length,4);
 const question=deck.questions.find(q=>q.id==='a::0');
 assert.equal(question.correctMeaning,'动作正在进行；结果状态持续；反复的动作');
 assert.deepEqual(question.unitIds,['a::0','a::1','aa::0']);
 assert.equal(question.usageCards.length,3);
 assert.equal(question.options.filter(o=>o.id!==question.correctOptionId).some(o=>/动作正在进行|结果状态持续|反复的动作/.test(o.text)),false);
});
