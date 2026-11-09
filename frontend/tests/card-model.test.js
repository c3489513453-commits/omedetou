import test from "node:test";
import assert from "node:assert/strict";

import { normalizeCard, normalizeDocument } from "../lib/card-model.js";

const fixture = {
  schema_version: "1.0",
  generated_at: "2026-09-28T16:30:00+08:00",
  document: { title: "第三册12课重点语法", type: "ordinary_pdf" },
  cards: [
    {
      id: "card_a82f06c01931",
      content: {
        grammar: "～にしても",
        reading: "～にしても",
        variants: ["～としても"],
        usages: [
          {
            meaning: "即使……也……",
            connection: "名词＋にしても",
            collocations: [],
            example: {
              ja: "忙しいにしても、電話ぐらいかけるべきだ。",
              reading: "いそがしいにしても、でんわぐらいかけるべきだ。",
              zh: "即使忙，也应该打个电话。",
              highlights: [
                { kind: "grammar", group: 0, start: 3, end: 7, surface: "にしても" }
              ]
            },
            notes: null
          },
          {
            meaning: "从某一立场来看。",
            connection: null,
            collocations: ["私にしても"],
            example: { ja: null, reading: null, zh: null, highlights: [] },
            notes: "资料未提供完整例句。"
          }
        ]
      },
      source: {
        display: "第三册12课重点语法",
        document_title: "第三册12课重点语法",
        document_type: "ordinary_pdf",
        level: null,
        volume: "第三册",
        lesson: "第12课",
        page: null
      },
      review: { status: "ready", issues: [], extraction_method: "mineru_text" }
    }
  ]
};

test("normalizes_json_1_0_without_renaming_fields", () => {
  const deck = normalizeDocument(fixture);

  assert.equal(deck.schema_version, "1.0");
  assert.equal(deck.document.title, "第三册12课重点语法");
  assert.equal(deck.cards[0].content.grammar, "～にしても");
  assert.equal(deck.cards[0].content.reading, "～にしても");
  assert.deepEqual(deck.cards[0].content.variants, ["～としても"]);
  assert.equal(deck.cards[0].source.display, "第三册12课重点语法");
  assert.equal(deck.cards[0].review.status, "ready");
});

test("preserves_multiple_usages", () => {
  const card = normalizeCard(fixture.cards[0]);

  assert.equal(card.content.usages.length, 2);
  assert.equal(card.content.usages[0].meaning, "即使……也……");
  assert.equal(card.content.usages[1].meaning, "从某一立场来看。");
});

test("expands_each_usage_into_an_independent_app_card", () => {
  const deck = normalizeDocument(fixture);

  assert.equal(deck.cards.length, 2);
  assert.equal(deck.cards[0].id, "card_a82f06c01931__usage_1");
  assert.equal(deck.cards[1].id, "card_a82f06c01931__usage_2");
  assert.equal(deck.cards[0].parent_id, "card_a82f06c01931");
  assert.equal(deck.cards[1].usage_index, 1);
  assert.equal(deck.cards[0].content.grammar, "～にしても");
  assert.equal(deck.cards[1].content.grammar, "～にしても");
  assert.equal(deck.cards[1].content.reading, "～にしても");
  assert.equal(
    deck.cards[0].content.usages[0].example.reading,
    "いそがしいにしても、でんわぐらいかけるべきだ。"
  );
  assert.deepEqual(deck.cards[0].content.usages[0].example.highlights, [
    { kind: "grammar", group: 0, start: 3, end: 7, surface: "にしても" }
  ]);
  assert.equal(deck.cards[0].content.usages.length, 1);
  assert.equal(deck.cards[1].content.usages[0].meaning, "从某一立场来看。");
});

test("normalizes_optional_values", () => {
  const card = normalizeCard(fixture.cards[0]);
  const secondUsage = card.content.usages[1];

  assert.equal(secondUsage.connection, null);
  assert.deepEqual(card.content.usages[0].collocations, []);
  assert.equal(secondUsage.example.ja, null);
  assert.equal(secondUsage.example.zh, null);
  assert.deepEqual(secondUsage.example.highlights, []);
  assert.deepEqual(card.review.issues, []);
});
