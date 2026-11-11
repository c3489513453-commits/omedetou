import { icon } from "./icons.js";

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function hasText(value) {
  return typeof value === "string" && value.trim().length > 0;
}

function renderWithNewlineBreaks(value) {
  const normalized = String(value).replace(/\\n/g, "\n");
  return escapeHtml(normalized).replace(/\r?\n/g, "<br>");
}

function grammarTitleFitStyle(grammar) {
  const wideSize = Number((18 / grammar.length).toFixed(3));
  const narrowSize = Number((14 / grammar.length).toFixed(3));
  return ` style="--grammar-title-fit:${wideSize}rem;--grammar-title-fit-narrow:${narrowSize}rem"`;
}

function renderVariants(variants) {
  if (!variants?.length) return "";
  return `
    <div class="variants" data-role="variants" aria-label="语法变体">
      <span class="field-label">変形</span>
      <div class="variant-list">
        ${variants.map((variant) => `<span class="variant-pill" data-role="variant">${escapeHtml(variant)}</span>`).join("")}
      </div>
    </div>
  `;
}

function renderHighlightedExample(example) {
  const text = example.ja;
  const highlights = Array.isArray(example.highlights) ? [...example.highlights] : [];
  if (!highlights.length) return escapeHtml(text);

  highlights.sort((left, right) => left.start - right.start || left.end - right.end);
  let cursor = 0;
  let html = "";

  for (const highlight of highlights) {
    const valid = highlight?.kind === "grammar"
      && Number.isInteger(highlight.group)
      && highlight.group >= 0
      && Number.isInteger(highlight.start)
      && Number.isInteger(highlight.end)
      && highlight.start >= cursor
      && highlight.start < highlight.end
      && highlight.end <= text.length
      && typeof highlight.surface === "string"
      && text.slice(highlight.start, highlight.end) === highlight.surface;

    if (!valid) return escapeHtml(text);

    html += escapeHtml(text.slice(cursor, highlight.start));
    html += `<mark class="example-grammar-highlight" data-highlight-group="${highlight.group}">${escapeHtml(highlight.surface)}</mark>`;
    cursor = highlight.end;
  }

  return html + escapeHtml(text.slice(cursor));
}

export function audioAttributes(url, label, unavailable, preferences) {
  const reason = preferences?.sound_enabled === false ? '声音已关闭' : preferences?.volume === 0 ? '音量为零' : null;
  return `aria-label="${reason ? `${label}（${reason}）` : url ? label : unavailable}"${url ? ` data-audio-url="${escapeHtml(url)}"` : ''}${!url || reason ? ' disabled' : ''}`;
}

function renderStudyPanel(example, notes, audioKey, preferences) {
  const hasExample = hasText(example?.ja) || hasText(example?.zh);
  const hasNotes = hasText(notes);
  if (!hasExample) return "";

  const slides = [];
  if (hasExample) {
    slides.push(`
      <section class="study-panel__slide" data-panel-kind="example">
        <p class="field-label">例文</p>
        ${hasText(example.ja) ? `<blockquote lang="ja" data-role="example-ja">${renderHighlightedExample(example)}<button class="example-audio-button" type="button" data-role="example-audio" ${audioAttributes(example.audio?.url, '播放日文例句读音', '暂无可用例句音频', preferences)} data-audio-key="${escapeHtml(audioKey)}">${icon("volume")}</button></blockquote>` : ""}
        ${hasText(example.zh) ? `<p class="example__translation" data-role="example-zh">${escapeHtml(example.zh)}</p>` : ""}
      </section>
    `);
  }
  if (hasNotes) {
    slides.push(`
      <section class="study-panel__slide study-panel__slide--notes" data-panel-kind="notes">
        <p class="field-label">注意</p>
        <p class="study-panel__note">${renderWithNewlineBreaks(notes)}</p>
      </section>
    `);
  }

  return `
    <figure class="study-panel" data-role="study-panel" data-active-panel="0" ${slides.length > 1 ? 'tabindex="0" aria-label="例文与注意，可左右切换"' : ""}>
      <div class="study-panel__viewport">
        <div class="study-panel__track" data-role="panel-track">${slides.join("")}</div>
      </div>
      ${slides.length > 1 ? `
        <div class="study-panel__dots" data-role="panel-dots" aria-label="内容页 1 / ${slides.length}">
          ${slides.map((_, index) => `<button class="study-panel__dot${index === 0 ? " is-active" : ""}" type="button" data-role="panel-dot" data-panel-index="${index}" aria-label="显示第 ${index + 1} 页"></button>`).join("")}
        </div>
      ` : ""}
    </figure>
  `;
}

function renderUsage(usage, index, total, cardId, preferences) {
  const number = String(index + 1).padStart(2, "0");
  const showUsageLabel = total > 1;
  return `
    <section class="usage${showUsageLabel ? " usage--numbered" : ""}" data-role="usage" aria-labelledby="usage-${number}">
      <div class="usage__body">
        <div class="usage__heading">
          ${showUsageLabel ? `<span class="usage__number" id="usage-${number}" aria-label="用法 ${number}">${number}</span>` : `<span class="sr-only" id="usage-${number}">用法</span>`}
          <div class="meaning" data-role="meaning">
            <p class="meaning__text">${escapeHtml(usage.meaning)}</p>
          </div>
        </div>
        ${hasText(usage.connection) ? `
          <div class="detail-row detail-row--connection" data-role="connection">
            <p class="field-label">接続</p>
            <p>${renderWithNewlineBreaks(usage.connection)}</p>
          </div>
        ` : ""}
        ${usage.collocations?.length ? `
          <div class="detail-row detail-row--collocations" data-role="collocations">
            <p class="field-label">よく使う形</p>
            <div class="collocation-list">
              ${usage.collocations.map((item) => `<span>${escapeHtml(item)}</span>`).join("")}
            </div>
          </div>
        ` : ""}
        ${renderStudyPanel(usage.example, usage.notes, `${cardId}:example:${index}`, preferences)}
      </div>
    </section>
  `;
}

function renderCardSource(source = {}) {
  const level=/^N[1-5]$/.test(source.level)?source.level:'';
  const exam=source.exam_frequency||{};
  const count=Number.isInteger(exam.count)&&exam.count>=0?exam.count:null;
  const sources=Array.isArray(exam.sources)?exam.sources.filter(hasText):[];
  if(!level&&count===null&&!sources.length)return '';
  return `<div class="grammar-card__metadata" data-role="grammar-source">${level||count!==null?`<div class="grammar-card__tags">${level?`<span class="grammar-level">${escapeHtml(level)}</span>`:''}${count!==null?`<span>考过 ${count} 次</span>`:''}</div>`:''}${sources.length?`<p class="grammar-source-text">真题：${sources.map(escapeHtml).join('；')}</p>`:''}</div>`;
}

export function renderGrammarCard(card, preferences, { usageCount = 1, usageIndex = 0, favorite } = {}) {
  const titleClass = card.content.grammar.length >= 8 ? " grammar-title--long" : "";
  const titleStyle = grammarTitleFitStyle(card.content.grammar);
  const metadata=renderCardSource(card.source);
  const parentId=card.parent_id||card.id.replace(/__usage_\d+$/,'');
  const owner=favorite?.owner==='library'?'library':'shared';
  const favoriteButton=`<button type="button" class="grammar-favorite${owner==='library'?' grammar-library-detail__favorite':''}" data-role="grammar-favorite" data-favorite-owner="${owner}" data-favorite-card="${escapeHtml(parentId)}" data-favorite-book="${escapeHtml(card.source?.book_title||card.source?.display||'')}" data-favorite-grammar="${escapeHtml(card.content.grammar)}" aria-pressed="${Boolean(favorite?.selected)}" aria-label="${favorite?.selected?'取消收藏':'收藏'}此语法"${favorite?.pending||!favorite?' disabled':''}>${icon('star')}</button>`;
  return `
    <article class="grammar-card" data-role="grammar-card" data-card-id="${escapeHtml(card.id)}">
      <header class="grammar-card__header">
        <div class="grammar-title-row${usageCount>1?' grammar-title-with-usages':''}"><h1 class="grammar-title${titleClass}"${titleStyle} data-role="grammar" lang="ja">${escapeHtml(card.content.grammar)}</h1>${favoriteButton}${usageCount > 1 ? `<div class="grammar-usage-selector" role="group" aria-label="选择语法用法">${Array.from({length:usageCount},(_,index)=>`<button type="button" data-meaning-usage-index="${index}" aria-label="用法 ${index+1}" aria-pressed="${index===usageIndex}">${index+1}</button>`).join('')}</div>` : ''}</div>
        ${hasText(card.content.reading)||metadata ? `<div class="grammar-reading-meta-row">${hasText(card.content.reading) ? `
          <div class="grammar-reading-row" data-role="grammar-reading-row">
            <p class="grammar-reading" data-role="grammar-reading" lang="ja">${escapeHtml(card.content.reading)}</p>
            <button class="grammar-audio-button" type="button" data-role="grammar-audio" ${audioAttributes(card.audio?.title?.url, '播放语法读音', '暂无可用语法音频', preferences)} data-audio-key="${escapeHtml(`${card.id}:title`)}">
              ${icon("volume")}
            </button>
          </div>
        ` : ""}${metadata}</div>` : ''}
        ${renderVariants(card.content.variants)}
      </header>
      <div class="grammar-card__content">
        ${card.content.usages.map((usage, index) => renderUsage(usage, index, card.content.usages.length, card.id, preferences)).join("")}
      </div>
    </article>
  `;
}

export function renderGrammarPreview(card, preferences) {
  const titleClass = card.content.grammar.length >= 8 ? ' grammar-title--long' : '';
  return `<article class="grammar-card grammar-card--preview" data-role="grammar-card" data-card-id="${escapeHtml(card.id)}" tabindex="0" aria-label="${escapeHtml(card.content.grammar)}，点击或按回车查看详情">
    <header class="grammar-card__header">
      <h1 class="grammar-title${titleClass}"${grammarTitleFitStyle(card.content.grammar)} data-role="grammar" lang="ja">${escapeHtml(card.content.grammar)}</h1>
      <div class="grammar-reading-row" data-role="grammar-reading-row">
        ${preferences?.show_reading === false || !hasText(card.content.reading) ? '' : `<p class="grammar-reading" data-role="grammar-reading" lang="ja">${escapeHtml(card.content.reading)}</p>`}
        <button class="grammar-audio-button" type="button" data-role="grammar-audio" ${audioAttributes(card.audio?.title?.url, '播放语法读音', '暂无可用语法音频', preferences)} data-audio-key="${escapeHtml(`${card.id}:title`)}">${icon('volume')}</button>
      </div>
    </header>
    <div class="grammar-preview__meanings">${card.content.usages.map(usage => `<p class="grammar-preview__meaning">${escapeHtml(usage.meaning)}</p>`).join('')}</div>
  </article>`;
}
