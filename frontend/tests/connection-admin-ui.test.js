import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const html = readFileSync(new URL('../../src/omedetou_admin/static/index.html', import.meta.url), 'utf8');
const app = readFileSync(new URL('../../src/omedetou_admin/static/app.js', import.meta.url), 'utf8');

test('admin exposes connection candidate and review workspace', () => {
  assert.match(html, /接续练习/);
  assert.match(app, /\/api\/connection-candidates/);
  assert.match(app, /生成选中卡片/);
  assert.match(app, /待发布/);
  assert.match(app, /\/api\/connection-generation-jobs/);
  assert.match(app, /connection-message/);
  assert.match(app, /接续练习 Dify 密钥/);
  assert.match(app, /\/api\/integrations\/connection-dify/);
});

test('card detail separates saving, warehousing and publishing without generation', () => {
  const detail=app.slice(app.indexOf('async function cardDetail('),app.indexOf('async function processing('));
  assert.match(detail, /放入仓库/);
  assert.match(detail, /发布整条语法/);
  assert.doesNotMatch(detail, />审核完成<|data-review-card-only/);
  assert.match(detail, /disposition/);
  assert.doesNotMatch(detail, /prepareGrammarCard\(api,card|workflow-action/);
  assert.doesNotMatch(detail, /\/review-complete|\/publish`|发布到学习端/);
  assert.doesNotMatch(app, /仅完成知识卡片审核/);
  assert.doesNotMatch(app, /审核并加入候选库/);
  assert.doesNotMatch(app, /暂不生成接续练习/);
});

test('sidebar has basic materials and processing management headings', () => {
  assert.match(html, /nav-group-title">基础资料<\/span>/);
  assert.match(html, /nav-group-title">解析管理<\/span>/);
  assert.doesNotMatch(html, /nav-group-title">[^<]*知识卡片<\/span>/);

});

test('connection workspace uses categorized cards instead of stacked sections', () => {
  assert.match(app, /CONNECTION_FILTERS/);
  assert.match(app, /data-connection-filter/);
  assert.match(app, /候选库/);
  assert.match(app, /生成失败/);
  assert.match(app, /待审核/);
  assert.match(app, /待发布/);
  assert.match(app, /已发布/);
  assert.match(app, /connection-card-list/);
  assert.match(app, /connection-settings/);
  assert.match(app, /data-retry-connection-job/);
  assert.match(app, /data-delete-connection-job/);
  assert.match(app, /删除记录/);
  assert.match(app, /data-select-all-connections/);
  assert.match(app, /generate-selected-connections/);
  assert.match(app, /generate-all-connections/);
  assert.match(app, /一键生成全部候选/);
  assert.match(app, /data-connection-search/);
  assert.match(app, /data-connection-source/);
  assert.match(app, /data-connection-level/);
  assert.match(app, /data-select-all-exercises/);
  assert.match(app, /批量删除/);
  assert.match(app, /批量发布/);
  assert.match(app, /批量放入待发布/);
});

test('pending connection exercise cards open a review detail page', () => {
  assert.match(app, /href="#\/connections\/\$\{item\.id\}\?\$\{params\}"/);
  assert.match(app, /async function connectionDetail/);
  assert.match(app, /\/api\/connection-exercises\/\$\{id\}/);
  assert.match(app, /data-approve-connection/);
  assert.match(app, /\/approve\?expected_version=/);
});
