import test from "node:test";
import assert from "node:assert/strict";

import { dataSources, grammarDeck } from "../data/grammar-cards.js";

test("loads three real cards from each selected final JSON file", () => {
  assert.deepEqual(dataSources, [
    "XMind综合2真实解析示例-最终.json",
    "第三册首批语法-最终合集.json"
  ]);
  assert.equal(grammarDeck.cards.length, 6);
  assert.deepEqual(
    grammarDeck.cards.map((card) => card.content.grammar),
    [
      "～ようになる",
      "～つもり",
      "～しか～ない",
      "（体言）について言えば",
      "名词/用言连体形）以外に～（动词否定性）ない（惯用型",
      "～とかいう"
    ]
  );
});

test("preserves source metadata from the real parsed cards", () => {
  assert.equal(grammarDeck.cards[0].source.document_type, "xmind");
  assert.equal(grammarDeck.cards[3].source.volume, "第三册");
  assert.match(grammarDeck.cards[3].source.document_title, /第三册/);
});
