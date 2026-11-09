const escape = value => String(value ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

export function renderTextbookFilter(items, selected = '') {
  const options = new Map(items.filter(book => book.scope_title).map(book => [book.scope_title, book.title || book.scope_title]));
  if (selected && !options.has(selected)) options.set(selected, selected);
  return `<select data-textbook-filter aria-label="筛选教材"><option value="">全部教材</option>${[...options].map(([scope, title]) => `<option value="${escape(scope)}"${scope === selected ? ' selected' : ''}>${escape(title)}</option>`).join('')}</select>`;
}

export function bindTextbookFilter(root, sourceSelector, items, selected, onChange) {
  root.querySelector(sourceSelector)?.insertAdjacentHTML('afterend', renderTextbookFilter(items, selected));
  root.querySelector('[data-textbook-filter]')?.addEventListener('change', event => onChange(event.target.value));
}
