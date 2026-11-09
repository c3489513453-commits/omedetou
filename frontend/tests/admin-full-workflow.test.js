import test from 'node:test';
import assert from 'node:assert/strict';
import { renderProcessingForm, renderProcessingJobs, renderDifyIntegration } from '../../src/omedetou_admin/static/components.js';
import { renderTextbookManagement } from '../../src/omedetou_admin/static/textbook-ui.js';

test('processing offers separate parse-only and complete-workflow submit buttons', () => {
  const html=renderProcessingForm();
  assert.match(html, /<button type="submit">开始解析<\/button>/);
  assert.match(html, /<button type="submit" data-full-workflow="true">一键生成全部<\/button>/);
});
test('automatic task distinguishes grammar completion from all stages ready', () => {
  const html=renderProcessingJobs([{id:3,textbook_id:'book',document_type:'ordinary_pdf',document_title:'test',status:'completed',auto_complete:true,full_workflow:{status:'processing',card_count:2,connection_count:1,audio_count:0,audio_total:4}}]);
  assert.match(html,/正在处理/);assert.match(html,/音频 0\/4/);
  assert.doesNotMatch(html,/全部就绪/);assert.match(html,/恢复完整流程/);
});
test('grammar and connection secrets have distinct configuration forms', () => {
  assert.match(renderDifyIntegration({}), /id="dify-form"/);
  assert.match(renderDifyIntegration({}, {connection:true}), /id="connection-dify-form"/);
  assert.match(renderDifyIntegration({}, {connection:true}), /接续练习 Dify/);
});

test('public textbook directory summarizes content without duplicating task recovery', () => {
  const html=renderTextbookManagement({items:[{id:'public',title:'公共教材',scope_title:'public',status:'ready',full_workflows:[{job_id:8,status:'failed',message:'音频生成失败',card_count:2,total:2,connection_count:2,audio_count:1,audio_total:4}]}]});
  assert.match(html,/存在问题/);assert.doesNotMatch(html,/完整流程任务 #8/);
  assert.doesNotMatch(html,/book_id=public|补充材料/);
});
