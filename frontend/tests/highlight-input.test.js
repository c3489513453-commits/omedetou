import test from 'node:test';
import assert from 'node:assert/strict';
import { locateHighlightSurface } from '../../src/omedetou_admin/static/components.js';

test('typing a unique original fragment locates its UTF-16 range instead of retaining invalid coordinates',()=>{
 const ja='黙っているのはじぶんの誤りを認めたことになる。';
 const result=locateHighlightSurface(ja,'ことになる','16');
 assert.deepEqual(result,{start:ja.indexOf('ことになる'),end:ja.indexOf('ことになる')+5,error:''});
 assert.equal(ja.slice(result.start,result.end),'ことになる');
 const emoji=locateHighlightSurface('😀ことになる。','ことになる','');
 assert.equal(emoji.start,2);assert.equal(emoji.end,7);
});
test('fragment entry rejects missing and ambiguous text while allowing an explicitly selected occurrence',()=>{
 assert.match(locateHighlightSurface('例文。','別の文','').error,/見つ|未找到/);
 assert.match(locateHighlightSurface('もあれば、もある。','も','').error,/多处/);
 assert.deepEqual(locateHighlightSurface('もあれば、もある。','も','5'),{start:5,end:6,error:''});
 assert.ok(locateHighlightSurface('例文。','','').error);
});
