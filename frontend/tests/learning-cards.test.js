import test from "node:test";
import assert from "node:assert/strict";

import { LearningCardsError, loadLearningCards } from "../data/learning-cards.js";

const schema12Document = {
  schema_version: "1.2",
  generated_at: "2026-10-04T20:42:54+08:00",
  document: { title: "已发布语法卡", type: "ordinary_pdf" },
  cards: [
    {
      id: "card_13d0fe4610fc",
      content: {
        grammar: "～ようになる",
        reading: "～ようになる",
        variants: [],
        usages: [
          {
            meaning: "表示状态变化。",
            connection: "動辞書形＋ようになる",
            collocations: [],
            example: {
              ja: "日本語に興味を持つようになりました。",
              reading: "にほんごにきょうみをもつようになりました。",
              zh: "开始对日语感兴趣了。",
              highlights: [
                { kind: "grammar", group: 0, start: 9, end: 17, surface: "ようになりました" }
              ]
            },
            notes: null
          },
          {
            meaning: "表示能力变化。",
            connection: null,
            collocations: [],
            example: { ja: null, reading: null, zh: null, highlights: [] },
            notes: null
          }
        ]
      },
      source: {
        display: "综合2 / 第一课 / ～ようになる",
        document_title: "综合2 第一课",
        document_type: "xmind",
        level: "N3",
        volume: "综合2",
        lesson: "第一课",
        page: null
      },
      review: { status: "ready", issues: [], extraction_method: "xmind_direct" }
    }
  ]
};

test("loads_schema_1_2_from_the_relative_learning_endpoint", async () => {
  const requests = [];
  const fetchImpl = async (url, options) => {
    requests.push({ url, options });
    return new Response(JSON.stringify(schema12Document), {
      status: 200,
      headers: { "content-type": "application/json" }
    });
  };

  const deck = await loadLearningCards({ fetchImpl });

  assert.equal(requests[0].url, "/api/learning/cards");
  assert.equal(requests[0].options.headers.accept, "application/json");
  assert.equal(deck.schema_version, "1.2");
  assert.equal(deck.cards.length, 2);
  assert.equal(deck.cards[0].parent_id, "card_13d0fe4610fc");
  assert.equal(deck.cards[1].usage_index, 1);
  assert.equal(deck.cards[0].content.reading, "～ようになる");
  assert.equal(
    deck.cards[0].content.usages[0].example.reading,
    "にほんごにきょうみをもつようになりました。"
  );
  assert.deepEqual(deck.cards[0].content.usages[0].example.highlights, [
    { kind: "grammar", group: 0, start: 9, end: 17, surface: "ようになりました" }
  ]);
  assert.equal(deck.cards[0].source.level, "N3");
  assert.equal(deck.cards[0].review.status, "ready");
});

test("rejects_non_successful_learning_responses", async () => {
  const fetchImpl = async () => new Response("backend failure", { status: 503 });

  await assert.rejects(
    loadLearningCards({ fetchImpl }),
    (error) => error instanceof LearningCardsError && error.status === 503
  );
});

test("rejects_documents_that_are_not_schema_1_2", async () => {
  const oldDocument = { ...schema12Document, schema_version: "1.1" };
  const fetchImpl = async () => new Response(JSON.stringify(oldDocument), { status: 200 });

  await assert.rejects(
    loadLearningCards({ fetchImpl }),
    (error) => error instanceof LearningCardsError && error.code === "unsupported_schema"
  );
});

test("preserves_an_empty_published_card_list", async () => {
  const emptyDocument = { ...schema12Document, cards: [] };
  const fetchImpl = async () => new Response(JSON.stringify(emptyDocument), { status: 200 });

  const deck = await loadLearningCards({ fetchImpl });

  assert.deepEqual(deck.cards, []);
});
