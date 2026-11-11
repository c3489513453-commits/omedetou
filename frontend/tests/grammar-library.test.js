import test from 'node:test';
import assert from 'node:assert/strict';
import { collectGrammarCards, grammarDetailCards, grammarListItems, renderGrammarList } from '../components/grammar-list.js';
import { resolveRoute, canonicalHash } from '../lib/app-router.js';
import { renderLearningHome } from '../components/learning-home.js';

const cards = ['a', 'b', 'c'].map(id => ({ id, content: { grammar: `语法${id}`, usages: [{ meaning: `隐藏含义${id}` }] } }));
const states = new Map([['a', { learned: true, favorite: true, wrong_count: 1 }], ['b', { learned: false, favorite: true, wrong_count: 4 }], ['c', { learned: true, favorite: false, wrong_count: 8 }]]);
test('usage projections regroup into parent grammar with every usage for details', () => {
  const projected = [0,1].map(i => ({ ...cards[0], id: `a__usage_${i+1}`, parent_id: 'a', usage_index: i, content: { ...cards[0].content, usages: [{ meaning: String(i) }] } }));
  const collected = collectGrammarCards(projected);
  assert.equal(collected.length, 1); assert.equal(collected[0].id, 'a');
  assert.deepEqual(collected[0].content.usages.map(u => u.meaning), ['0','1']);
  const detail = grammarDetailCards(collected);
  assert.deepEqual(detail.map(c => c.id), ['a__usage_1','a__usage_2']);
  assert.deepEqual(detail.map(c => c.content.usages.length), [1,1]);
  assert.deepEqual(detail.map(c => c.parent_id), ['a','a']);
  assert.deepEqual(detail.map(c => c.content.usages[0].meaning), ['0','1']);
});
test('list tabs and descending mistakes preserve stable detail order', () => {
  assert.deepEqual(grammarListItems(cards, states, 'learned').map(c => c.id), ['a', 'c']);
  assert.deepEqual(grammarListItems(cards, states, 'unlearned').map(c => c.id), ['b']);
  assert.deepEqual(grammarListItems(cards, states, 'favorite', true).map(c => c.id), ['b', 'a']);
  assert.deepEqual(cards.map(c => c.id), ['a','b','c']);
});
test('meaning stays out of hidden markup and is individually revealed safely', () => {
  const props = { title: '<教材>', cards, states, tab: 'learned', sorted: false, revealed: new Set(), pending: new Set() };
  const hidden = renderGrammarList(props);
  assert.doesNotMatch(hidden, /隐藏含义/);
  assert.doesNotMatch(hidden, /&lt;教材&gt;|<教材>/);
  const revealed = renderGrammarList({ ...props, revealed: new Set(['a']) });
  assert.match(revealed, /隐藏含义a/);
  assert.doesNotMatch(revealed, /隐藏含义c/);
});
test('home cover opens guarded canonical grammar list route', () => {
  assert.equal(resolveRoute('#/learning/grammar-list'), 'grammar-list');
  assert.equal(canonicalHash('#/learning/grammar-list'), '#/learning/grammar-list');
  assert.match(renderLearningHome({ book: { display: '测试教材', title: '测试教材', total: 3 } }), /class="learning-book-feature__cover" data-route="grammar-list"/);
});
