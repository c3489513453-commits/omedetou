const escape = value => String(value ?? '').replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;').replaceAll('"', '&quot;').replaceAll("'", '&#39;');
export const detailIcon = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true"><path d="M14 20H4V3h13v7"/><circle cx="15" cy="14" r="4"/><path d="m18 17 4 4"/></svg>';
const favoriteIcon = selected => `<svg viewBox="0 0 24 24" fill="${selected ? 'currentColor' : 'none'}" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round" aria-hidden="true"><path d="m12 2 3.1 6.3 6.9 1-5 4.9 1.2 6.8-6.2-3.2L5.8 21 7 14.2 2 9.3l6.9-1Z"/></svg>`;

export function collectGrammarCards(cards) {
  const groups = new Map();
  for (const card of cards) {
    const id = card.parent_id ?? card.id;
    if (!groups.has(id)) groups.set(id, { ...card, id, content: { ...card.content, usages: [] } });
    groups.get(id).content.usages.push(...card.content.usages);
  }
  return [...groups.values()];
}

export function grammarDetailCards(cards) {
  return cards.flatMap(card => card.content.usages.map((usage, index) => ({
    ...card, id: `${card.id}__usage_${index + 1}`, parent_id: card.id, usage_index: index,
    content: { ...card.content, usages: [usage] }
  })));
}

export function grammarListItems(cards, states, tab, sorted = false) {
  const items = cards.filter(card => tab === 'favorite' ? states.get(card.id)?.favorite : Boolean(states.get(card.id)?.learned) === (tab === 'learned'));
  return sorted ? items.sort((a, b) => (states.get(b.id)?.wrong_count ?? 0) - (states.get(a.id)?.wrong_count ?? 0)) : items;
}

export function renderGrammarList({ title, cards, states, tab, sorted, revealed, pending, message = '' }) {
  const items = grammarListItems(cards, states, tab, sorted);
  return `<section class="grammar-library"><header class="grammar-library__header"><button type="button" data-library-back aria-label="返回学习首页">‹</button><div><h1>语法列表</h1></div><span></span></header>
    <div class="grammar-library__tabs" role="tablist" aria-label="语法分类">${[['learned','已学语法'],['unlearned','未学语法'],['favorite','收藏语法']].map(([key, label]) => `<button type="button" role="tab" id="grammar-tab-${key}" aria-selected="${tab === key}" aria-controls="grammar-library-rows" data-library-tab="${key}">${label}</button>`).join('')}</div>
    <div class="grammar-library__toolbar"><span>共 ${items.length} 条语法</span><button type="button" data-library-sort aria-pressed="${sorted}" aria-label="按错次从高到低排序"><span>错次</span><svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" aria-hidden="true"><path d="M3 5h14M3 10h9M3 15h4"/></svg></button></div>
    <p class="grammar-library__message" role="status">${escape(message)}</p>
    <div class="grammar-library__rows" id="grammar-library-rows" role="tabpanel" aria-labelledby="grammar-tab-${tab}" tabindex="0">${items.length ? items.map(card => {
      const state = states.get(card.id) ?? {}; const visible = revealed.has(card.id);
      return `<article class="grammar-library__row"><div class="grammar-library__name"><h2 title="${escape(card.content.grammar)}">${escape(card.content.grammar)}</h2>${state.wrong_count ? `<small>错 ${state.wrong_count} 次</small>` : ''}</div>
      <button type="button" class="grammar-library__meaning${visible ? ' is-revealed' : ''}" data-library-reveal="${escape(card.id)}" aria-expanded="${visible}" aria-label="${visible ? '隐藏' : '显示'}${escape(card.content.grammar)}的含义">${visible ? escape(card.content.usages.map(u => u.meaning).join('；')) : ''}</button>
      <div class="grammar-library__actions"><button type="button" data-library-detail="${escape(card.id)}" aria-label="查看${escape(card.content.grammar)}详情">${detailIcon}</button><button type="button" data-library-favorite="${escape(card.id)}" aria-pressed="${Boolean(state.favorite)}" aria-label="${state.favorite ? '取消收藏' : '收藏'}${escape(card.content.grammar)}"${pending.has(card.id) ? ' disabled' : ''}>${favoriteIcon(state.favorite)}</button></div></article>`;
    }).join('') : '<p class="grammar-library__empty">这里还没有语法</p>'}</div></section>`;
}
