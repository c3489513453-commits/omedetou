import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

import { STATUS_META, buildCardFormPayload, cardDeletionNavigation, highlightSurfaceForRange, parseHighlightRows, renderCompleteCardFields, renderDifyIntegration, renderHighlightDraftPreview, renderHighlightPreview, renderImportPanel, renderProcessingForm, renderProcessingJobs, renderSourceEditor, renderSourceManagement, renderSplitDraftSaveResult, renderUsageEditorCards, validateHighlightRows } from '../../src/omedetou_admin/static/components.js';

test('every workflow status has Chinese text and a visible icon', () => {
  const required = ['pending_review', 'has_issues', 'edited_pending_confirmation', 'published', 'archived', 'processing_failed'];
  assert.deepEqual(Object.keys(STATUS_META), required);
  for (const status of required) {
    assert.match(STATUS_META[status].label, /[\u4e00-\u9fff]/);
    assert.ok(STATUS_META[status].icon.length > 0);
  }
});

test('card form payload keeps editable grammar fields and stable id', () => {
  const payload = buildCardFormPayload({
    id: 'card_a82f06c01931', grammar: '～にしても', variants: '～としても\n～にしたって',
    reading: '～にしても', meaning: '即使', connection: '名词＋にしても', collocations: '私にしても\n誰にしても', ja: '忙しいにしても。', exampleReading: 'いそがしいにしても。', zh: '即使很忙。',
  }, { source: { document_type: 'ordinary_pdf' }, review: { extraction_method: 'mineru_text' } });
  assert.equal(payload.id, 'card_a82f06c01931');
  assert.deepEqual(payload.content.variants, ['～としても', '～にしたって']);
  assert.deepEqual(payload.content.usages[0].collocations, ['私にしても', '誰にしても']);
  assert.equal(payload.content.usages[0].example.ja, '忙しいにしても。');
  assert.equal(payload.content.reading, '～にしても');
  assert.equal(payload.content.usages[0].example.reading, 'いそがしいにしても。');
});

test('complete review renders every usage, source, issue, and explicit empty value', () => {
  const html = renderCompleteCardFields({
    content: { grammar: '～にしても', reading: '～にしても', variants: [], usages: [
      { meaning: '含义一', connection: null, collocations: [], example: { ja: null, reading: null, zh: null }, notes: null },
      { meaning: '含义二', connection: '名词＋', collocations: ['固定搭配'], example: { ja: '例文', reading: 'れいぶん', zh: '例句' }, notes: '注意' },
    ]},
    source: { display: '扫描教材', document_title: '教材', document_type: 'scanned_pdf', level: null, volume: null, lesson: null, page: null },
    review: { status: 'needs_review', issues: ['等级待确认'], extraction_method: 'mineru_ocr' },
  });
  assert.match(html, /用法 1/); assert.match(html, /用法 2/);
  assert.match(html, /含义一/); assert.match(html, /含义二/);
  assert.match(html, /等级待确认/); assert.match(html, /扫描教材/);
  assert.match(html, />空值</);
  assert.doesNotMatch(html, /待检查/);
  assert.match(html, /class="review-problem"[^>]*>等级待确认/);
  assert.match(html, /语法 reading/); assert.match(html, /例句 reading/); assert.match(html, /れいぶん/);
});

test('card audit displays extracted exam counts and sources without an editable statistics form',()=>{
  const render=frequency=>renderCompleteCardFields({content:{usages:[]},source:{exam_frequency:frequency}});
  const both=render({count:4,sources:['N5-2017.7真题','<N1出处>']});
  assert.match(both,/考试信息/);assert.match(both,/考过次数/);assert.match(both,/4 次/);
  assert.match(both,/N5-2017.7真题/);assert.match(both,/&lt;N1出处&gt;/);
  assert.doesNotMatch(both,/<input[^>]*exam|start_year|end_year/);
  const countOnly=render({count:0});
  assert.match(countOnly,/0 次/);assert.match(countOnly,/考试出处<\/dt><dd>未提供/);
  const sourcesOnly=render({sources:['N5-2017.7真题']});
  assert.match(sourcesOnly,/考过次数<\/dt><dd>未提供/);assert.doesNotMatch(sourcesOnly,/0 次/);
  assert.doesNotMatch(render(undefined),/考试信息/);
  assert.doesNotMatch(render({}),/考试信息/);
});

test('knowledge list controls expose every status so counts reconcile with all cards', async () => {
  const { LIST_FILTERS } = await import('../../src/omedetou_admin/static/components.js');
  assert.deepEqual(LIST_FILTERS.statuses.map(item => item.value), ['', 'has_issues', 'pending_review', 'edited_pending_confirmation', 'processing_failed', 'archived', 'published']);
  assert.deepEqual(LIST_FILTERS.sources.map(item => item.value), ['', 'ordinary_pdf', 'scanned_pdf', 'xmind']);
});

test('knowledge cards mirror categorized filters and selected-card batch actions', () => {
  const app = readFileSync(new URL('../../src/omedetou_admin/static/app.js', import.meta.url), 'utf8');
  assert.match(app, /class="knowledge-categories"/);
  assert.match(app, /data-role="knowledge-level"/);
  assert.match(app, /class="knowledge-batch-bar"/);
  assert.match(app, /data-role="select-knowledge-card"/);
  assert.match(app, /data-action="select-all-knowledge"/);
  assert.match(app, /data-action="bulk-stage-cards"/);
  assert.match(app, /data-action="bulk-publish-cards"/);
  assert.match(app, /data-action="bulk-delete-cards"/);
  assert.match(app, /批量操作完成/);
});

test('each usage renders as its own editable knowledge card with readings', () => {
  const html = renderUsageEditorCards('～にしても', '～にしても', ['～としても'], [
    { meaning: '含义一', connection: null, collocations: [], example: { ja: null, reading: null, zh: null }, notes: null },
    { meaning: '含义二', connection: '名词＋', collocations: ['固定搭配'], example: { ja: '例文', reading: 'れいぶん', zh: '例句' }, notes: '注意' },
  ]);
  assert.match(html, /知识卡片 1/);
  assert.match(html, /知识卡片 2/);
  assert.equal((html.match(/class="usage-card-grammar"[^>]*>～にしても</g) || []).length, 2);
  assert.match(html, /name="usage-0-notes"/);
  assert.match(html, /name="usage-1-collocations"/);
  assert.equal((html.match(/class="usage-editor-card"/g) || []).length, 2);
  assert.equal((html.match(/name="grammar-[01]"/g) || []).length, 2);
  assert.equal((html.match(/name="variants-[01]"/g) || []).length, 2);
  assert.equal((html.match(/name="reading-[01]"/g) || []).length, 2);
  assert.doesNotMatch(html, /data-shared-field/);
  assert.match(html, /name="usage-1-reading"[^>]*>れいぶん/);
  assert.equal((html.match(/class="usage-card-reading"/g) || []).length, 2);
});

test('usage cards keep their original width and append horizontally', () => {
  const css = readFileSync(new URL('../../src/omedetou_admin/static/styles.css', import.meta.url), 'utf8');
  assert.match(css, /\.detail-columns\s*\{[^}]*grid-template-columns:520px max-content/);
  assert.match(css, /\.usage-editor-grid\s*\{[^}]*grid-auto-flow:column/);
  assert.match(css, /\.usage-editor-grid\s*\{[^}]*grid-auto-columns:520px/);
  assert.match(css, /\.editor\s*\{[^}]*background:transparent/);
});

test('card detail uses all viewport width outside the sidebar', () => {
  const css = readFileSync(new URL('../../src/omedetou_admin/static/styles.css', import.meta.url), 'utf8');
  const app = readFileSync(new URL('../../src/omedetou_admin/static/app.js', import.meta.url), 'utf8');
  assert.match(css, /body\.detail-view main\s*\{[^}]*max-width:none/);
  assert.match(app, /document\.body\.classList\.toggle\('detail-view', Boolean\(match\)\)/);
});

test('legacy multi-json import component remains compatible for other consumers', () => {
  const html = renderImportPanel();
  assert.match(html, /上传并导入/);
  assert.match(html, /type="file"[^>]*accept="\.json,application\/json"[^>]*multiple/);
  assert.match(html, /导入后自动刷新知识卡片/);
});

test('cards route no longer exposes or binds JSON importing', () => {
  const app = readFileSync(new URL('../../src/omedetou_admin/static/app.js', import.meta.url), 'utf8');
  const cards = app.slice(app.indexOf('async function cards()'), app.indexOf('async function cardDetail('));
  assert.doesNotMatch(cards, /renderImportPanel|json-import|json-files|importNotice|\/api\/imports\/json/);
  assert.match(cards, /cardBatchNotice/);
});

test('sidebar places source tools in their requested sections', () => {
  const html = readFileSync(new URL('../../src/omedetou_admin/static/index.html', import.meta.url), 'utf8');
  assert.match(html, /基础资料<\/span><a href="#\/cards">[^<]*知识卡片<\/a><a href="#\/connections">[^<]*接续练习<\/a><a href="#\/audio">[^<]*音频管理/);
  assert.match(html, /解析管理<\/span><a href="#\/processing">资料解析<\/a><a href="#\/textbooks">教材管理/);

});

test('audio batch generation uses the selected voice and text saving does not generate', () => {
  const app = readFileSync(new URL('../../src/omedetou_admin/static/app.js', import.meta.url), 'utf8');
  assert.match(app, /data-role="batch-voice"/);
  assert.match(app, /\/api\/audio\/cards\/\$\{cardId\}\/regenerate/);
  assert.doesNotMatch(app, /save-override[\s\S]{0,500}await generate\(\[created\.id\]\)/);
});

test('audio bulk review actions follow the visible filtered cards', () => {
  const app = readFileSync(new URL('../../src/omedetou_admin/static/app.js', import.meta.url), 'utf8');
  assert.match(app, /stage-all-visible/);
  assert.match(app, /publish-all-visible/);
  assert.match(app, /\/api\/audio\/cards\/\$\{cardId\}\/unpublish/);
  assert.match(app, /filters\.status==='generated'/);
  assert.match(app, /delete-selected/);
  assert.match(app, /method:'DELETE'/);
});

test('processing form changes fields for all three source types', () => {
  const ordinary = renderProcessingForm('ordinary_pdf');
  const scanned = renderProcessingForm('scanned_pdf');
  const xmind = renderProcessingForm('xmind');
  assert.match(ordinary, /accept="\.pdf,\.docx,\.png,\.jpg,\.jpeg,\.webp,\.bmp"/);
  assert.match(ordinary, /name="pdf_start"/);
  assert.doesNotMatch(ordinary, /name="declared_level"/);
  assert.match(scanned, /name="pdf_start"[^>]*required/);
  assert.match(scanned, /name="pdf_end"[^>]*required/);
  assert.match(scanned, /name="declared_level"[^>]*required/);
  assert.match(xmind, /accept="\.xmind,application\/xmind"/);
  assert.doesNotMatch(xmind, /name="pdf_start"|name="declared_level"/);
  assert.match(xmind, /id="xmind-lessons"/);
  assert.match(xmind, /选择 XMind 文件后/);
});

test('xmind processing discovers lessons and creates one job per checked lesson', () => {
  const app = readFileSync(new URL('../../src/omedetou_admin/static/app.js', import.meta.url), 'utf8');
  assert.match(app, /xmind-lessons/);
  assert.match(app, /xmind_lesson_path/);
  assert.match(app, /Promise\.all/);
  assert.match(app, /topic_count/);
  assert.match(app, /lesson\.topic_count===0\?'disabled'/);
});

test('processing jobs show phases and retry only failed work', () => {
  const html = renderProcessingJobs([
    { id: 1, status: 'parsing', document_title: '教材', document_type: 'scanned_pdf', result_summary: {} },
    { id: 2, status: 'failed', document_title: '导图', document_type: 'xmind', error_summary: 'Dify 未启动', result_summary: {} },
  ]);
  assert.match(html, /正在解析/);
  assert.match(html, /处理失败/);
  assert.equal((html.match(/data-retry-job=/g) || []).length, 1);
  assert.doesNotMatch(html, /api[_ -]?key/i);
});

test('dify setup shows only configuration state and masked suffix', () => {
  const html = renderDifyIntegration({ configured: true, reachable: true, masked_suffix: 'alue' });
  assert.match(html, /Dify 已连接/);
  assert.match(html, /末四位：alue/);
  assert.match(html, /type="password"/);
  assert.doesNotMatch(html, /app-very-secret-value/);
});

test('source review fields are editable', () => {
  const html = renderSourceEditor({ document_title: '教材', document_type: 'scanned_pdf', level: null, volume: null, lesson: null, page: null, display: '教材' });
  assert.match(html, /name="source-level"/);
  assert.match(html, /option value="N2"/);
  assert.match(html, /name="source-page"/);
  assert.match(html, /name="source-display"/);
});

test('source management renders sources, batches and destructive controls', () => {
  const html = renderSourceManagement({ documents: [{ title: 'book.pdf', document_type: 'application/pdf', card_count: 3, file_versions: [{id:1,sha256:'abc',size_bytes:10}], records: [{ id: 7, batch_id:7, kind: 'processing', pdf_start: 99, pdf_end: 101, declared_level: 'N2', lesson:null, status:'completed', card_count: 3, issue_count: 1 }] }], unattached_batches: [] });
  assert.match(html, /book\.pdf/);
  assert.match(html, /99–101/);
  assert.match(html, /N2/);
  assert.match(html, /1 个文件版本/);
  assert.match(html, /处理完成/);
  assert.match(html, /href="#\/cards\?batch=7"/);
  assert.match(html, /data-delete-batch="7"/);
});

test('detail review keeps the page and uses a stored review queue', () => {
  const app = readFileSync(new URL('../../src/omedetou_admin/static/app.js', import.meta.url), 'utf8');
  assert.match(app, /sessionStorage\.setItem\('card-review-queue'/);
  assert.match(app, /JSON\.parse\(sessionStorage\.getItem\('card-review-queue'\)/);
  assert.doesNotMatch(app, /review-complete[^\n]+location\.hash='\/cards\?status=archived'/);
});

test('sidebar consolidates source management into processing', () => {
  const html = readFileSync(new URL('../../src/omedetou_admin/static/index.html', import.meta.url), 'utf8');
  assert.match(html, /资料解析<\/a><a href="#\/textbooks">教材管理/);
  assert.doesNotMatch(html, /href="#\/sources"/);
});

test('each usage card can be removed while the last usage is protected', () => {
  const many = renderUsageEditorCards('～ていく', '～ていく', [], [
    { meaning: '顺序', example: {} }, { meaning: '远离', example: {} }, { meaning: '持续', example: {} },
  ]);
  const single = renderUsageEditorCards('～ていく', '～ていく', [], [{ meaning: '顺序', example: {} }]);
  assert.equal((many.match(/data-remove-usage=/g) || []).length, 3);
  assert.match(many, /移除此用法/);
  assert.doesNotMatch(many, /data-remove-usage="0" disabled/);
  assert.match(single, /data-remove-usage="0" disabled/);
});

test('source editor and a single numbered usage panel fit inside the available page width', () => {
  const css = readFileSync(new URL('../../src/omedetou_admin/static/card-detail.css', import.meta.url), 'utf8');
  const app = readFileSync(new URL('../../src/omedetou_admin/static/app.js', import.meta.url), 'utf8');
  assert.match(css, /\.detail-columns\s*\{[^}]*grid-template-columns:minmax/);
  assert.match(css, /\.usage-editor-card\[hidden\]/);
  assert.match(app, /class="card-metadata-column"/);
  assert.match(app, /bindUsageCardTabs/);
});

test('multiple usage editors have numbered tabs and keep all fields in the form',()=>{
 const html=renderUsageEditorCards('～とする','とする',[],[{meaning:'看成',example:{}},{meaning:'假如',example:{}},{meaning:'决定',example:{}}]);
 assert.match(html,/role="tablist" aria-label="选择知识卡片"/);
 assert.match(html,/data-usage-tab="2"[^>]*>3<\/button>/);
 assert.match(html,/data-usage-index="1"[^>]*hidden/);
 for(const index of [0,1,2])assert.ok(html.includes(`name="usage-${index}-meaning"`));
});

test('deleting a database card advances within the frozen review queue', () => {
  const middle = cardDeletionNavigation({ ids: ['card_a', 'card_b', 'card_c'], context: 'status=pending_review' }, 'card_b');
  const last = cardDeletionNavigation({ ids: ['card_a', 'card_b'], context: '' }, 'card_b');
  const only = cardDeletionNavigation({ ids: ['card_a'], context: '' }, 'card_a');
  assert.deepEqual(middle.queue.ids, ['card_a', 'card_c']);
  assert.equal(middle.destination, 'card_c');
  assert.equal(last.destination, 'card_a');
  assert.equal(only.destination, null);
});

test('card save sends each remaining usage as an independent card draft', () => {
  const app = readFileSync(new URL('../../src/omedetou_admin/static/app.js', import.meta.url), 'utf8');
  assert.match(app, /querySelectorAll\('\.usage-editor-card'\)/);
  assert.match(app, /data-remove-usage/);
  assert.match(app, /cardDeletionNavigation/);
  assert.doesNotMatch(app, /data-shared-field/);
  assert.match(app, /\/split-draft/);
  assert.match(app, /usage_index:index/);
  assert.match(app, /grammar:f\.get\(`grammar-\$\{index\}`\)/);
  assert.match(app, /reading:f\.get\(`reading-\$\{index\}`\)/);
  assert.match(app, /variants:f\.get\(`variants-\$\{index\}`\)/);
  assert.match(app, /reading:f\.get\(`usage-\$\{index\}-reading`\)/);
  assert.match(app, /catch\(error\).*#message/s);
  assert.match(app, /保存失败/);
});

test('highlight preview renders trusted utf16 ranges and rejects mismatches', () => {
  const valid = renderHighlightPreview({ ja: '😀しかない。', highlights: [
    { kind: 'grammar', group: 0, start: 2, end: 4, surface: 'しか' },
    { kind: 'grammar', group: 0, start: 4, end: 6, surface: 'ない' },
  ]});
  const invalid = renderHighlightPreview({ ja: '例文', highlights: [
    { kind: 'grammar', group: 0, start: 0, end: 1, surface: '誤' },
  ]});

  assert.match(valid, /😀<mark[^>]*>しか<\/mark><mark[^>]*>ない<\/mark>。/);
  assert.match(invalid, /高亮范围无效/);
  assert.match(invalid, /例文/);
});

test('highlight editor preserves groups and numeric utf16 ranges', () => {
  const html = renderUsageEditorCards('～しか～ない', '～しか～ない', [], [{
    meaning: '限定', example: { ja: 'これしかない。', reading: 'これしかない。', zh: '只有这个。', highlights: [
      { kind: 'grammar', group: 0, start: 2, end: 4, surface: 'しか' },
      { kind: 'grammar', group: 0, start: 4, end: 6, surface: 'ない' },
    ] },
  }]);
  const parsed = parseHighlightRows([
    { group: '0', start: '2', end: '4', surface: 'しか' },
    { group: '0', start: '4', end: '6', surface: 'ない' },
  ]);

  assert.equal((html.match(/class="highlight-editor-row"/g) || []).length, 2);
  assert.match(html, /data-add-highlight="0"/);
  assert.match(html, /data-remove-highlight/);
  assert.deepEqual(parsed, [
    { kind: 'grammar', group: 0, start: 2, end: 4, surface: 'しか' },
    { kind: 'grammar', group: 0, start: 4, end: 6, surface: 'ない' },
  ]);
});

test('highlight range helper fills exact utf16 surfaces including emoji', () => {
  const ja = '部屋の中にテレビもあれば、冷蔵庫もあります。';
  assert.equal(highlightSurfaceForRange(ja, 9, 12), 'あれば');
  assert.equal(highlightSurfaceForRange(ja, 17, 21), 'あります');
  assert.equal(highlightSurfaceForRange('😀しかない。', 0, 2), '😀');
  assert.equal(highlightSurfaceForRange('😀しかない。', 1, 2), null);
});

test('manual utf16 ranges override stale surfaces and still explain grouping issues', () => {
  const ja = '部屋の中にテレビもあれば、冷蔵庫もあります。';
  const rows = [
    { group: '0', start: '9', end: '12', surface: 'ああれば' },
    { group: '2', start: '17', end: '21', surface: 'ああります' },
  ];
  const result = validateHighlightRows(ja, rows);
  const html = renderHighlightDraftPreview(ja, rows);

  assert.deepEqual(result.errors, [
    '第 2 行组号不连续：组 0 后应为组 0 或 1，不能直接使用组 2',
  ]);
  assert.deepEqual(result.highlights.map(item => item.surface), ['あれば', 'あります']);
  assert.match(html, /<mark[^>]*>あれば<\/mark>/);
  assert.match(html, /<mark[^>]*>あります<\/mark>/);
  assert.match(html, /第 2 行组号不连续/);
});

test('highlight draft preview accepts non-contiguous ranges in the same group', () => {
  const html = renderHighlightDraftPreview('部屋の中にテレビもあれば、冷蔵庫もあります。', [
    { group: '0', start: '9', end: '12', surface: 'あれば' },
    { group: '0', start: '17', end: '21', surface: 'あります' },
  ]);
  assert.match(html, /<mark[^>]*>あれば<\/mark>/);
  assert.match(html, /<mark[^>]*>あります<\/mark>/);
  assert.doesNotMatch(html, /高亮输入有误/);
});

test('highlight draft validation rejects blank numeric fields instead of coercing them to zero', () => {
  const result = validateHighlightRows('例文', [
    { group: '', start: '', end: '1', surface: '例' },
  ]);
  assert.deepEqual(result.errors, [
    '第 1 行组号不能为空，且必须是大于等于 0 的整数',
    '第 1 行起点不能为空，且必须是大于等于 0 的整数',
  ]);
});

test('split draft result keeps created cards visible and reloads only without a split', () => {
  const split = renderSplitDraftSaveResult(['card_new_a', 'card_new_b'], 'status=pending_review');
  const ordinary = renderSplitDraftSaveResult([], 'status=pending_review');

  assert.equal(split.shouldReload, false);
  assert.match(split.html, /已拆分出 2 张独立卡片/);
  assert.match(split.html, /href="#\/cards\/card_new_a\?status=pending_review"/);
  assert.match(split.html, /href="#\/cards\/card_new_b\?status=pending_review"/);
  assert.equal(split.disableSave, true);
  assert.equal(split.disableCardActions, true);
  assert.equal(ordinary.shouldReload, true);
  assert.equal(ordinary.disableSave, false);
  assert.equal(ordinary.disableCardActions, false);
  assert.equal(ordinary.html, '');
});

test('split save disables stale review and publish actions', () => {
  const app = readFileSync(new URL('../../src/omedetou_admin/static/app.js', import.meta.url), 'utf8');
  assert.match(app, /outcome\.disableCardActions/);
  assert.match(app, /\[data-review-choice\],#publish/);
});

test('highlight preview escapes malformed group values and malformed shapes remain repairable', () => {
  const injected = renderHighlightPreview({ ja: '例文', highlights: [
    { kind: 'grammar', group: '\"><img src=x onerror=alert(1)>', start: 0, end: 1, surface: '例' },
  ]});
  const malformedObject = renderUsageEditorCards('～例', '～れい', [], [
    { meaning: '示例', example: { ja: '例文', reading: 'れいぶん', zh: '例句', highlights: {} } },
  ]);
  const malformedItem = renderUsageEditorCards('～例', '～れい', [], [
    { meaning: '示例', example: { ja: '例文', reading: 'れいぶん', zh: '例句', highlights: [null] } },
  ]);

  assert.doesNotMatch(injected, /<img/);
  assert.match(injected, /高亮范围无效/);
  assert.match(malformedObject, /高亮范围无效/);
  assert.match(malformedObject, /data-add-highlight="0"/);
  assert.match(malformedItem, /高亮范围无效/);
  assert.match(malformedItem, /data-add-highlight="0"/);
});

test('highlight surface starts from its range and permits direct text editing', () => {
  const html = renderUsageEditorCards('～例', '～れい', [], [
    { meaning: '示例', example: { ja: '部屋の中にテレビもあれば、冷蔵庫もあります。', highlights: [
      { kind: 'grammar', group: 0, start: 9, end: 12, surface: 'ああれば' },
    ] } },
  ]);
  assert.match(html, /data-highlight-field="surface"[^>]*value="あれば"/);
  assert.doesNotMatch(html, /data-highlight-field="surface"[^>]*readonly/);
});


test('example reading editor is optional and explains original Japanese audio synthesis', () => {
 const html=renderUsageEditorCards('文法','ぶんぽう',[],[{meaning:'含义',connection:'接续',collocations:[],example:{ja:'例文です。',reading:null,zh:'例句',highlights:[]},notes:null}]);
 assert.doesNotMatch(html,/reading-field-missing/);
 assert.match(html,/选填，留空不影响审核/);
 assert.match(html,/例句音频使用日文原文合成/);
 assert.match(html,/aria-describedby="example-reading-hint-0"/);
});
