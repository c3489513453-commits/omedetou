import test from 'node:test';
import assert from 'node:assert/strict';
import {renderProcessingForm,renderProcessingConnections} from '../../src/omedetou_admin/static/components.js';
import {filterTextbooks,paginateTextbooks,renderTextbookManagement} from '../../src/omedetou_admin/static/textbook-ui.js';

test('processing target distinguishes material name, existing ids and new textbook name',()=>{
 const html=renderProcessingForm('ordinary_pdf',[{id:'p',title:'同名',custom:false},{id:'u',title:'同名',custom:true,owner_email:'u@test'}]);
 assert.match(html,/材料名称/);assert.match(html,/补充已有教材/);assert.match(html,/新建公共教材/);
 assert.match(html,/name="textbook_id"/);assert.match(html,/value="u"/);assert.match(html,/u@test/);
 const settings=renderProcessingConnections({configured:false},{configured:false});
 assert.match(settings,/<details[^>]*processing-connections/);assert.match(settings,/<summary[^>]*>Dify/);
 assert.match(settings,/id="dify-form"/);assert.match(settings,/id="connection-dify-form"/);
});
test('textbook directory filters and paginates without duplicate upload/task panels',()=>{
 const items=[{id:'p',title:'公共',scope_title:'公共',status:'ready',total:3},{id:'u',title:'用户书',scope_title:'private:u',custom:true,owner_user_id:'owner',owner_email:'u@test',status:'failed',total:2}];
 assert.deepEqual(filterTextbooks(items,{kind:'user',q:'u@test'}).map(b=>b.id),['u']);
 assert.deepEqual(filterTextbooks(items,{kind:'public'}).map(b=>b.id),['p']);
 assert.equal(paginateTextbooks(items,2,1).items[0].id,'u');
 const html=renderTextbookManagement({items});
 assert.doesNotMatch(html,/新增公共教材|用户上传记录|data-textbook-create|textbook-upload-table/);
 assert.doesNotMatch(html,/查看材料记录|补充材料|上传／补充教材/);assert.match(html,/编辑信息/);assert.match(html,/存在问题|问题语法/);
 assert.match(html,/data-textbook-edit="p"/);assert.doesNotMatch(html,/#\/(cards|connections|audio|processing)\?/);
});
