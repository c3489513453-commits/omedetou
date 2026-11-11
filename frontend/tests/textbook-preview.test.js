import test from 'node:test';
import assert from 'node:assert/strict';
import { dailyOptions, planDays, mountTextbookPreview } from '../lib/textbook-preview.js';

test('daily goals retain fifty-item tiers and use the remaining quantity for the last tier', () => {
  assert.deepEqual(dailyOptions(125), [50, 100, 25]);
  assert.deepEqual(dailyOptions(30), [30]);
  assert.deepEqual(dailyOptions(100), [50, 100]);
  assert.deepEqual(dailyOptions(85), [50, 35]);
  assert.deepEqual(dailyOptions(0), []);
});
test('completion estimate uses remaining grammar and rounds up partial days', () => {
  assert.equal(planDays(850, 230, 50), 13);
  assert.equal(planDays(125, 0, 125), 1);
  assert.equal(planDays(125, 125, 50), 0);
});

function previewHarness(onClose = () => {}) {
  const elements = new Map();
  const element = key => {
    if (!elements.has(key)) elements.set(key, {
      dataset: {}, style: {}, scrollTop: 0, scrollLeft: 0,
      events: {}, addEventListener(type, fn) { this.events[type] = fn; },
      setAttribute() {}, focus() {}, setCustomValidity() {}, reportValidity() {},
    });
    return elements.get(key);
  };
  const root = {
    innerHTML: '<p>学习主页</p>',
    querySelector: element,
    querySelectorAll(selector) {
      const attribute = { '[data-tab]': 'data-tab', '[data-book]': 'data-book' }[selector];
      if (!attribute) return [];
      return [...root.innerHTML.matchAll(new RegExp(`${attribute}="([^"]+)"`, 'g'))].map(match => {
        const el = element(`[${attribute}="${match[1]}"]`);
        el.dataset[attribute === 'data-tab' ? 'tab' : 'book'] = match[1];
        return el;
      });
    },
  };
  mountTextbookPreview(root, { initialTab: 'books', onClose });
  return { root, element, click: key => element(key).onclick() };
}

test('custom submission shows a pending full cover on the first shelf slot and returns home without selecting it', () => {
  let closes = 0;
  const h = previewHarness(() => closes++);
  h.click('[data-book="0"]');
  h.element('[data-custom-name]').events.input({ target: { value: '我的 <语法> 教材', setCustomValidity() {} } });
  h.element('[data-custom-description]').events.input({ target: { value: '每日复习' } });
  h.element('[data-custom-files]').events.change({ target: { files: [{ name: '语法.pdf', type: 'application/pdf' }] } });
  assert.match(h.root.innerHTML, /语法.pdf/);
  assert.doesNotMatch(h.root.innerHTML, /已选材料|<h3>/);
  h.click('[data-tp="confirm"]');
  assert.match(h.root.innerHTML, /正在解析中，学习其它教材/);
  assert.match(h.root.innerHTML, /语法数量待解析/);
  assert.match(h.root.innerHTML, /我的 &lt;语法&gt; 教材/);
  assert.equal((h.root.innerHTML.match(/aria-busy="true"/g) ?? []).length, 2);
  assert.match(h.root.innerHTML, /data-book="1"[^>]*aria-pressed="true"/);
  assert.match(h.root.innerHTML, /每日复习/);
  assert.doesNotMatch(h.root.innerHTML, /data-custom-name/);
  h.click('[data-book="2"]');
  assert.match(h.root.innerHTML, /正在学习/);
  h.click('[data-book="1"]');
  assert.match(h.root.innerHTML, /正在解析中，学习其它教材/);
  h.click('[data-tp="confirm"]');
  assert.equal(closes, 1);
  assert.equal(h.root.innerHTML, '<p>学习主页</p>');
  const reopened = previewHarness();
  assert.match(reopened.root.innerHTML, /我的 &lt;语法&gt; 教材/);
  assert.match(reopened.root.innerHTML, /正在学习/);
  reopened.click('[data-book="1"]');
  assert.match(reopened.root.innerHTML, /正在解析中，学习其它教材/);
});


test('textbook level labels compress only consecutive actual levels', async () => {
  const {formatTextbookLevels,renderTextbookCover}=await import('../components/textbook-cover.js');
  assert.equal(formatTextbookLevels(['N3','N1','N2','N2']),'N1-N3');
  assert.equal(formatTextbookLevels(['N1','N3']),'N1 · N3');
  assert.equal(formatTextbookLevels(['N1','N2','N4','N5']),'N1-N2 · N4-N5');
  assert.equal(formatTextbookLevels(['N5']),'N5');
  assert.equal(formatTextbookLevels([]),'未标注等级');
  assert.match(renderTextbookCover({title:'测试教材',levels:['N1','N2','N3']}),/<small>N1-N3<\/small>/);
});
