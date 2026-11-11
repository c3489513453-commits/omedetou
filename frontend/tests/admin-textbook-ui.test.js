import test from 'node:test';
import assert from 'node:assert/strict';
import { renderProcessingForm } from '../../src/omedetou_admin/static/components.js';
import { renderTextbookManagement } from '../../src/omedetou_admin/static/textbook-ui.js';

test('source upload offers all five independent coverage choices without replacing scanned page level', () => {
  for (const type of ['ordinary_pdf', 'scanned_pdf', 'xmind']) {
    const html = renderProcessingForm(type);
    for (const level of ['N1', 'N2', 'N3', 'N4', 'N5']) {
      assert.match(html, new RegExp(`type="checkbox" name="coverage_levels" value="${level}"`));
    }
    if (type === 'scanned_pdf') assert.match(html, /name="declared_level"/);
  }
});

test('processing form groups upload and textbook fields with visible actions and conditional required options',()=>{
 const ordinary=renderProcessingForm('ordinary_pdf');
 assert.match(ordinary,/class="processing-upload-zone"/);
 assert.match(ordinary,/data-processing-step="material"/);
 assert.match(ordinary,/data-processing-step="textbook"/);
 assert.match(ordinary,/class="processing-form-options"/);
 assert.doesNotMatch(ordinary,/<details[^>]*class="processing-form-options"[^>]* open/);
 assert.match(ordinary,/class="processing-form-footer"/);
 assert.match(renderProcessingForm('scanned_pdf'),/<details[^>]*class="processing-form-options"[^>]* open/);
});

test('textbook management preserves ownership and metadata without redundant navigation', () => {
  const html = renderTextbookManagement({ items: [
    { id: 'book_a', title: '蓝宝书', scope_title: '蓝宝书', description: '简介 <安全>', levels: ['N1', 'N3'], color: '#687e87', total: 8, status: 'ready' },
    { id: 'book_b', title: '个人笔记', scope_title: 'custom:book_b', description: '', levels: ['N2'], color: '#89977e', custom: true, owner_id: 'user_a', total: 0, status: 'processing' },
  ] });
  assert.match(html, /简介 &lt;安全&gt;/);
  assert.doesNotMatch(html, /简介 <安全>/);
  assert.match(html, /仅本人可见/);
  assert.match(html, /正在处理/);
  for (const section of ['cards', 'connections', 'audio', 'processing']) assert.ok(!html.includes(`#/${section}?book=`));
  assert.match(html, /data-textbook-edit="book_a"/);
  assert.match(html, /name="description"/);
  assert.doesNotMatch(html, /data-textbook-create/);
});

test('textbook information replaces duplicate job details and navigation', () => {
  const html = renderTextbookManagement({items:[{id:'private', title:'笔记',scope_title:'private:x',custom:true,ingestion_status:'ready',connection_status:'failed',audio_status:'failed',audio_total:2,audio_count:1,audio_failures:[{asset_id:3,error_summary:'引擎离线'}],jobs:[{filename:'notes.pdf',status:'failed',error_summary:'需要人工修正'}]}]}, {items:[{textbook_name:'<资料>',owner_user_id:'owner',status:'client_reported_failure',stage:'client_network',error_summary:'网络断开',files:[{filename:'a.pdf',size_bytes:12}]}],total:1,page:1,page_size:50});
  assert.match(html,/知识卡片/);assert.match(html,/接续练习/);assert.match(html,/默认音频/);
  assert.match(html,/存在问题/);assert.doesNotMatch(html,/引擎离线|需要人工修正/);
  assert.doesNotMatch(html,/book_id=private|补充材料|查看材料记录/);
  assert.doesNotMatch(html,/用户上传记录|用户端报告失败/);
  assert.match(html,/编辑信息/);
});


test('public textbook shelving is separate from content readiness and excludes private books',()=>{
 const html=renderTextbookManagement({items:[{id:'draft',title:'准备中的书',listed:false,status:'ready'},{id:'live',title:'已上架书',listed:true,status:'processing'},{id:'private',title:'私人书',custom:true,status:'ready'}]});
 assert.match(html,/name="listing"/);
 assert.match(html,/data-textbook-listing="draft" data-listed="true">上架教材/);
 assert.match(html,/data-textbook-listing="live" data-listed="false">下架教材/);
 assert.doesNotMatch(html,/data-textbook-listing="private"/);
 assert.match(html,/生产就绪/);assert.match(html,/未上架/);assert.match(html,/已上架/);
});

test('textbooks form a tab strip with one active work area and always visible workflow tools',()=>{
 const html=renderTextbookManagement({items:[{id:'a',title:'教材一'},{id:'b',title:'教材二'}]},{workflow_book:'b'});
 assert.match(html,/role="tablist" aria-label="选择教材"/);
 assert.match(html,/data-textbook-tab="b"[^>]*aria-selected="true"/);
 assert.match(html,/data-textbook-panel="a"[^>]*hidden/);
 assert.doesNotMatch(html,/data-textbook-panel="b"[^>]*hidden/);
 assert.match(html,/<section[^>]*data-grammar-workflow="b"/);
 assert.match(html,/data-workflow-select-page/);
});
