import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { puzzleWorkspaceMarkup } from '../../src/omedetou_admin/static/puzzle-ui.js';

test('uploaded assets and configured months share one editable list', () => {
  const html = puzzleWorkspaceMarkup(
    {items: [{id: 8, name: 'December', year_month: '2026-12', versions: [{id: 9, asset_id: 4, status: 'published', piece_count: 25, thumbnail_url: '/thumb'}]}]},
    {items: [{id: 11, year_month: '2026-12', local_date: '2026-12-03', piece_id: 'piece-07', practice_session_id: 'round'}]},
    {items: [{id: 3, original_filename: 'field.png', preview_url: '/asset-3', width: 600, height: 500}, {id: 4, original_filename: 'winter.png', preview_url: '/asset-4', width: 600, height: 500}]},
    '2026-10',
  );
  assert.match(html, /上传图片素材/);
  assert.match(html, /只保存到素材库/);
  assert.match(html, /<th>图片<\/th>/);
  assert.match(html, /<th>名称<\/th>/);
  assert.match(html, /<th>生效月份<\/th>/);
  assert.match(html, /<th>是否发布<\/th>/);
  assert.doesNotMatch(html, /发放记录/);
  assert.match(html, /field\.png/);
  assert.match(html, /winter\.png/);
  assert.match(html, /data-configure-asset="3"/);
  assert.match(html, /data-edit-puzzle="8"/);
  assert.doesNotMatch(html, /已发放 1 块/);
  assert.match(html, /form="edit-8"[^>]+name="file"/);
  assert.doesNotMatch(html, /确认替换/);
  assert.match(html, /data-unpublish-puzzle="8"/);
  assert.match(html, /生成 5 × 5 拼图/);
  assert.match(html, /data-delete-asset="3"/);
  assert.match(html, /data-delete-puzzle="8"/);
  assert.doesNotMatch(html, /<label>名称/);
  assert.doesNotMatch(html.slice(html.indexOf('<table')), /<label>生效月份/);
  assert.match(html, /data-puzzle-search/);
  assert.match(html, /data-puzzle-status/);
  assert.match(html, /data-puzzle-month/);
  assert.match(html, /aria-label="拼图分页"/);
  assert.doesNotMatch(html, /配置选中的图片/);
  assert.doesNotMatch(html, /<h2>月份拼图<\/h2>/);
  assert.doesNotMatch(html, /<h2>发放记录<\/h2>/);
});

test('delete buttons require an inline second click instead of a browser dialog', () => {
  const source = readFileSync(new URL('../../src/omedetou_admin/static/puzzle-ui.js', import.meta.url), 'utf8');
  assert.doesNotMatch(source, /window\.confirm/);
  assert.match(source, /确认删除/);
});

test('historical puzzle is locked while current puzzle can replace its image', () => {
  const data = {items: [
    {id: 1, name: 'September', year_month: '2026-09', versions: [{id: 2, asset_id: 3, status: 'published', piece_count: 25, thumbnail_url: '/old'}]},
    {id: 4, name: 'October', year_month: '2026-10', versions: [{id: 5, asset_id: 6, status: 'published', piece_count: 25, thumbnail_url: '/current'}]},
  ]};
  const assets = {items: [
    {id: 3, original_filename: 'old.png', preview_url: '/asset-old', width: 500, height: 500},
    {id: 6, original_filename: 'current.png', preview_url: '/asset-current', width: 500, height: 500},
  ]};
  const html = puzzleWorkspaceMarkup(data, {items: []}, assets, '2026-10');
  assert.match(html, /历史月份已锁定/);
  assert.match(html, /form="edit-4"[^>]+name="file"/);
  assert.doesNotMatch(html, /id="replace-1"/);
  assert.doesNotMatch(html, /data-delete-puzzle="1"/);
  assert.doesNotMatch(html, /data-delete-puzzle="4"/);
});
