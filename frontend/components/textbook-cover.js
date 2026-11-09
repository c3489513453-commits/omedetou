const escape = value => String(value ?? '').replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;').replaceAll('"', '&quot;');

export function formatTextbookLevels(levels = []) {
  const numbers=[...new Set(levels.filter(level=>/^N[1-5]$/.test(level)).map(level=>Number(level.slice(1))))].sort((a,b)=>a-b);
  const ranges=[];
  for(let index=0;index<numbers.length;index++){
    const start=numbers[index];let end=start;
    while(numbers[index+1]===end+1)end=numbers[++index];
    ranges.push(start===end?`N${start}`:`N${start}-N${end}`);
  }
  return ranges.join(' · ') || '未标注等级';
}

export function renderTextbookCover(book, small = false) {
  if (book.custom && !book.id && !book.scope_title) return `<div class="tp-cover tp-cover--blank${small ? ' tp-cover--small' : ''}"><span class="tp-blank-plus" aria-hidden="true">＋</span></div>`;
  const color = /^#[0-9a-f]{6}$/i.test(book.color) ? book.color : '#687e87';
  const level = book.levels?.length ? formatTextbookLevels(book.levels) : book.level ?? formatTextbookLevels();
  const subtitle = book.subtitle ?? (book.custom ? '专属语法教材' : '日本语语法');
  return `<div class="tp-cover${small ? ' tp-cover--small' : ''}" style="--book-color:${color}" role="img" ${book.processing ? `aria-busy="true" aria-label="${book.status === 'waiting_configuration' ? '教材等待解析服务' : '教材正在解析'}"` : `aria-label="${escape(book.title ?? book.display)}封面"`}><span>日本語の学び</span><strong>${escape(book.title ?? book.display)}</strong><i>${escape(subtitle)}</i><small>${escape(level)}</small><em>文 法</em>${book.processing ? `<div class="tp-cover-loading"><span class="tp-cover-spinner" aria-hidden="true"></span><span>${book.status === 'waiting_configuration' ? '等待解析服务' : '解析中'}</span></div>` : ''}</div>`;
}
