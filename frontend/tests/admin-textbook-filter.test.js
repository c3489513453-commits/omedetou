import test from 'node:test';
import assert from 'node:assert/strict';
import { renderTextbookFilter } from '../../src/omedetou_admin/static/textbook-filter.js';

test('textbook filter submits the scope while displaying the book name safely', () => {
  const html = renderTextbookFilter([{ title: '我的<教材>', scope_title: 'user:1::book"A' }], 'user:1::book"A');
  assert.match(html, /<option value="">全部教材<\/option>/);
  assert.match(html, /value="user:1::book&quot;A" selected/);
  assert.match(html, /我的&lt;教材&gt;/);
});
test('empty lists allow all books and retain a previously linked selection', () => {
  assert.equal((renderTextbookFilter([]).match(/<option /g) ?? []).length, 1);
  assert.match(renderTextbookFilter([], 'legacy'), /value="legacy" selected>legacy/);
});
