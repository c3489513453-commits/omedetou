import test from "node:test";
import assert from "node:assert/strict";
import * as books from "../lib/learning-books.js";

const deck = { cards: [
  { id: "a-1", parent_id: "a", source: { display: "第1页", book_title: "蓝宝书", level: "N1" } },
  { id: "a-2", parent_id: "a", source: { display: "第1页", book_title: "蓝宝书", level: "N1" } },
  { id: "b", source: { display: "第2页", book_title: "蓝宝书", level: "N2" } },
  { id: "c", source: { display: "第1课", book_title: "综合教程", level: null } },
  { id: "d", source: { display: "<script>", book_title: "<script>", level: "N3" } }
] };

test("published books group by source.book_title across page displays", () => {
  assert.equal(typeof books.collectLearningBooks, "function");
  const list = books.collectLearningBooks(deck);
  assert.deepEqual(list.map(book => [book.display, book.total, book.levels]), [
    ["蓝宝书", 2, ["N1", "N2"]],
    ["综合教程", 1, []],
    ["<script>", 1, ["N3"]]
  ]);
});

test('legacy display fallback matches the auxiliary filter after trimming', () => {
  const cards = [
    { id: 'legacy', source: { display: '  Old Book  ', book_title: ' ', level: null } },
    { id: 'new', source: { display: 'page', book_title: ' New Book ', level: 'N1' } }
  ];
  const source = { cards };
  assert.deepEqual(books.collectLearningBooks(source).map(book => book.display), ['Old Book', 'New Book']);
  assert.deepEqual(books.filterAuxiliaryDeck(source, 'Old Book', []).cards.map(card => card.id), ['legacy']);
  assert.deepEqual(books.filterAuxiliaryDeck(source, 'New Book', ['N1']).cards.map(card => card.id), ['new']);
});

test('unassigned grammar accompanies every selected grade within the same book', () => {
  for (const level of ['N1','N2','N3','N4','N5']) {
    assert.deepEqual(books.filterAuxiliaryDeck(deck,'综合教程',[level]).cards.map(c=>c.id), ['c']);
  }
});
