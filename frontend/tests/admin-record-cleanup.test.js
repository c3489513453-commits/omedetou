import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { runInNewContext } from 'node:vm';
import { LIST_FILTERS } from '../../src/omedetou_admin/static/components.js';
import { renderProcessingFilters } from '../../src/omedetou_admin/static/processing-records.js';
import { safeWorkflowReturn } from '../../src/omedetou_admin/static/grammar-workflow-ui.js';

test('knowledge cards load and bind filters without a JSON upload panel or import notice', async () => {
  const app = readFileSync(new URL('../../src/omedetou_admin/static/app.js', import.meta.url), 'utf8');
  const source = app.slice(app.indexOf('async function cards()'), app.indexOf('async function cardDetail('));
  const bound = [];
  const root = { innerHTML: '', querySelectorAll: () => [], querySelector(selector) {
    assert.doesNotMatch(selector, /json-|import-message/);
    return { addEventListener(type) { bound.push([selector, type]); } };
  } };
  const storage = {getItem(key) { assert.notEqual(key, 'importNotice'); return ''; }, removeItem(key) { assert.notEqual(key, 'importNotice'); }};
  await runInNewContext(source + '\ncards()', {
    root, URLSearchParams, safeWorkflowReturn, location: {hash: '#/cards?batch=7&book=book-a'}, sessionStorage: storage,
    api: async path => path === '/api/textbooks' ? {items: []} : {items: [], total: 0, page: 1, pages: 1},
    LIST_FILTERS, escapeHtml: value => value, bindTextbookFilter() {}, bindContentSelection() {},
    renderImportPanel() { assert.fail('JSON upload panel must not be rendered'); },
  });
  assert.match(root.innerHTML, /知识卡片/);
  assert.match(root.innerHTML, /导入批次 7/);
  assert.doesNotMatch(root.innerHTML, /json-import|json-files|type="file"/);
  assert.ok(bound.some(([selector]) => selector === '#source'));
  assert.ok(bound.some(([selector]) => selector === '#search'));
});

test('processing filters hide deleted batches but retain removed material history', () => {
  const html = renderProcessingFilters();
  assert.doesNotMatch(html, /value="deleted"/);
  assert.match(html, /value="removed"/);
  assert.match(html, /value="failed"/);
});
