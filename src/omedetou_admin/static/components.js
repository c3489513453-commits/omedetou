export const STATUS_META = {
  pending_review: { label: '待校验', icon: '◷' },
  has_issues: { label: '存在问题', icon: '!' },
  edited_pending_confirmation: { label: '有修改待校验', icon: '✎' },
  published: { label: '内容已校验', icon: '✓' },
  archived: { label: '仓库', icon: '▣' },
  processing_failed: { label: '处理失败', icon: '×' },
};

export const LIST_FILTERS = {
  statuses: [
    { value: '', label: '全部卡片' },
    { value: 'has_issues', label: '存在问题' },
    { value: 'pending_review', label: '待校验' },
    { value: 'edited_pending_confirmation', label: '有修改待校验' },
    { value: 'processing_failed', label: '处理失败' },
    { value: 'archived', label: '仓库' },
    { value: 'published', label: '内容已校验' },
  ],
  sources: [
    { value: '', label: '全部来源' },
    { value: 'ordinary_pdf', label: '普通 PDF' },
    { value: 'scanned_pdf', label: '扫描 PDF' },
    { value: 'xmind', label: 'XMind' },
  ],
};

export function statusBadge(status) {
  const meta = STATUS_META[status] || { label: status, icon: '?' };
  return `<span class="status status-${status}"><b aria-hidden="true">${meta.icon}</b>${meta.label}</span>`;
}

export function renderImportPanel(message = '') {
  return `<section class="import-panel"><div><h2>上传并导入</h2><p>选择 Dify 最终输出的 JSON；缺少字段的卡片也会导入并标记为待核验。导入后自动刷新知识卡片。</p></div>
    <form id="json-import"><input id="json-files" type="file" accept=".json,application/json" multiple required><button type="submit">导入数据库</button></form>
    <p id="import-message" role="status">${esc(message)}</p></section>`;
}

const PROCESSING_STATUS = {
  queued: '等待处理', parsing: '正在解析', generating: 'Dify 清洗中', validating: '正在校验',
  waiting_review: '等待人工核验', completed: '处理完成', failed: '处理失败',
};

export function renderProcessingForm(type = 'ordinary_pdf', books = [], state = {}) {
  const isPdf = type !== 'xmind'; const scanned = type === 'scanned_pdf';
  const accept = type==='ordinary_pdf' ? '.pdf,.docx,.png,.jpg,.jpeg,.webp,.bmp' : scanned ? '.pdf,application/pdf' : '.xmind,application/xmind';
  const mode=state.book_mode || (books.length?'existing':'new');
  return `<form id="processing-form" class="processing-form">
    <div class="processing-form-fields"><section class="processing-form-section" data-processing-step="material"><h3><span>01</span>上传材料</h3>
    <label class="processing-file-type">资料类型<select name="document_type"><option value="ordinary_pdf" ${type==='ordinary_pdf'?'selected':''}>PDF / 图片 / Word</option><option value="scanned_pdf" ${scanned?'selected':''}>扫描 PDF</option><option value="xmind" ${type==='xmind'?'selected':''}>XMind</option></select></label>
    <label class="processing-upload-field">原始资料<span class="processing-upload-zone"><strong>选择要解析的文件</strong><small>${type==='xmind'?'XMind 思维导图':scanned?'扫描版 PDF 文档':'PDF · 图片 · Word'}</small><input name="source_file" type="file" accept="${accept}" required></span></label>
    <label class="processing-material-name">材料名称 <small>选填，默认使用文件名</small><input name="document_title" value="${esc(state.document_title||'')}" placeholder="例如：第三册第二课"></label></section>
    <section class="processing-form-section" data-processing-step="textbook"><h3><span>02</span>归属教材</h3>
    <label class="processing-book-mode">归属教材<select name="book_mode"><option value="existing"${mode==='existing'?' selected':''}>补充已有教材</option><option value="new"${mode==='new'?' selected':''}>新建公共教材</option></select></label>
    <div data-existing-textbook${mode==='existing'?'':' hidden'}><label class="processing-book-search">查找教材<input name="textbook_search" type="search" value="${esc(state.textbook_search||'')}" placeholder="搜索教材名称或所属用户"></label><label>选择教材<select name="textbook_id"${mode==='existing'?' required':' disabled'}><option value="">请选择教材</option>${books.map(book=>`<option value="${esc(book.id)}"${state.textbook_id===book.id?' selected':''}>${esc(book.title)} · ${book.custom?'用户教材：'+esc(book.owner_email||book.owner_user_id):'公共教材'}</option>`).join('')}</select></label></div>
    <div data-new-textbook${mode==='new'?'':' hidden'}><label>新教材名称<input name="book_title" value="${esc(state.book_title||'')}"${mode==='new'?' required':' disabled'} placeholder="提交解析时创建，例如：综合日语第三册"></label><p class="processing-target-hint">提交后创建一本公共教材，之后可继续补充材料。</p></div><p data-textbook-target-hint class="processing-target-hint"></p>
    </section><details class="processing-form-options"${scanned||state.pdf_start||state.pdf_end?' open':''}><summary><span>03</span>解析范围与等级<small>${scanned?'扫描 PDF 必填':'选填'}</small></summary><div class="processing-options-fields">
    <fieldset class="textbook-levels"><legend>教材语法覆盖范围（可多选）</legend>${['N1','N2','N3','N4','N5'].map(level=>`<label><input type="checkbox" name="coverage_levels" value="${level}">${level}</label>`).join('')}<small>教材覆盖范围与单页／单条语法的等级独立保存。</small></fieldset>
    ${isPdf ? `<div class="page-fields"><label>PDF 起始页<input name="pdf_start" type="number" min="1" value="${esc(state.pdf_start||'')}" ${scanned?'required':''}></label><label>PDF 结束页<input name="pdf_end" type="number" min="1" value="${esc(state.pdf_end||'')}" ${scanned?'required':''}></label></div>` : ''}
    ${scanned ? `<label>N 等级<select name="declared_level" required><option value="">请选择</option>${['N1','N2','N3','N4','N5'].map(v=>`<option${state.declared_level===v?' selected':''}>${v}</option>`).join('')}</select></label>` : ''}</div></details>
    ${type === 'xmind' ? `<fieldset id="xmind-lessons"><legend>选择要处理的课程</legend><p>选择 XMind 文件后，将在本地读取可选课次。</p></fieldset>` : ''}
    </div><footer class="processing-form-footer"><div class="processing-submit-actions"><button type="submit">开始解析</button><button type="submit" data-full-workflow="true">一键生成全部</button></div><p class="processing-full-hint">开始解析仅生成知识卡片；一键生成按材料支持的内容生成练习与默认音频。</p><p id="processing-message" role="status"></p></footer>
  </form>`;
}

export function renderProcessingConnections(grammar,connection) {
  return `<details class="processing-connections"><summary>Dify 连接配置</summary><div class="processing-connection-panel"><div class="processing-connection-heading"><strong>解析服务设置</strong><button type="button" data-close-connections>关闭</button></div>${renderDifyIntegration(grammar)}${renderDifyIntegration(connection,{connection:true})}</div></details>`;
}

export function renderProcessingJobs(items) {
  if (!items.length) return '<div class="empty">还没有资料解析任务</div>';
  return `<div class="job-list">${items.map(job => `<article class="job-card"><div><small>${esc(job.document_type)}${job.auto_complete ? ' · 一键完整流程' : ''}</small><h3>${esc(job.document_title)}</h3><span class="job-status status-${job.status}">${job.auto_complete && job.full_workflow ? esc(({ready:'全部就绪',failed:'流程失败',waiting_review:'待人工核对',waiting_configuration:'等待服务配置',processing:'正在处理'})[job.full_workflow.status] || '正在处理') : PROCESSING_STATUS[job.status] || esc(job.status)}</span>${job.auto_complete && job.full_workflow ? `<p>语法卡片 ${Number(job.full_workflow.card_count)||0} · 接续 ${Number(job.full_workflow.connection_count)||0} · 音频 ${Number(job.full_workflow.audio_count)||0}/${Number(job.full_workflow.audio_total)||0}</p>${job.full_workflow.message ? `<p>${esc(job.full_workflow.message)}</p>` : ''}` : ''}${job.error_summary?`<p class="job-error">${esc(job.error_summary)}</p>`:''}</div><div class="job-actions">${job.auto_complete && job.textbook_id && job.full_workflow?.status !== 'ready' ? `<button data-resume-full-workflow="${esc(job.textbook_id)}">恢复完整流程</button>` : job.status==='failed'?`<button data-retry-job="${job.id}">从失败步骤重试</button>`:''}${job.status==='completed'||job.status==='waiting_review'?`<a href="#/cards${job.book_title ? `?book=${encodeURIComponent(job.book_title)}` : ''}">查看知识卡片</a>`:''}${job.auto_complete && job.textbook_id?'<a href="#/textbooks">查看完整处理状态</a>':''}</div></article>`).join('')}</div>`;
}

export function renderDifyIntegration(state, { connection = false } = {}) {
  const status = state.configured ? (state.reachable ? 'Dify 已连接' : 'Dify 已配置，但当前无法连接') : '尚未配置 Dify';
  return `<section class="dify-setup"><div><h2>${connection ? '接续练习 Dify 连接' : '语法 Dify 连接'}</h2><p data-dify-connection-status>${status}${state.masked_suffix ? ` · 密钥末四位：${esc(state.masked_suffix)}` : ''}</p><small>请填写${connection ? '接续练习' : '语法提取'}工作流“访问 API”中的 app- 密钥，不是模型服务的 sk- 密钥。</small></div><form id="${connection ? 'connection-dify-form' : 'dify-form'}"><input name="api_key" type="password" autocomplete="new-password" placeholder="粘贴 app- 开头的工作流密钥" required><button type="submit">保存并检测</button></form><p id="${connection ? 'connection-dify-message' : 'dify-message'}" role="status"></p></section>`;
}

export function buildCardFormPayload(values, base) {
  const lines = (values.variants || '').split(/\r?\n/).map(v => v.trim()).filter(Boolean);
  const collocations = (values.collocations || '').split(/\r?\n/).map(v => v.trim()).filter(Boolean);
  return {
    ...base,
    id: values.id,
    content: {
      grammar: values.grammar.trim(), reading: values.reading.trim(), variants: lines,
      usages: [{ meaning: values.meaning.trim(), connection: values.connection.trim() || null,
        collocations, example: { ja: values.ja.trim() || null, reading: values.exampleReading.trim() || null, zh: values.zh.trim() || null }, notes: null }],
    },
  };
}

const esc = value => String(value ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const shown = value => value === null || value === undefined || value === '' || (Array.isArray(value) && value.length === 0)
  ? '空值' : esc(Array.isArray(value) ? value.join('、') : value);

export function parseHighlightRows(rows) {
  return rows.map(row => ({
    kind: 'grammar', group: Number(row.group), start: Number(row.start), end: Number(row.end), surface: String(row.surface ?? ''),
  }));
}

export function highlightSurfaceForRange(ja, startValue, endValue) {
  const start = Number(startValue); const end = Number(endValue);
  if (!Number.isInteger(start) || !Number.isInteger(end) || start < 0 || end <= start || end > String(ja ?? '').length) return null;
  const text = String(ja ?? '');
  const startsInsidePair = start < text.length && text.charCodeAt(start) >= 0xdc00 && text.charCodeAt(start) <= 0xdfff;
  const endsInsidePair = end < text.length && text.charCodeAt(end) >= 0xdc00 && text.charCodeAt(end) <= 0xdfff;
  if (startsInsidePair || endsInsidePair) return null;
  return text.slice(start, end);
}

export function locateHighlightSurface(ja, surface, startValue = '') {
  const text = String(ja ?? ''), fragment = String(surface ?? '');
  const failure = error => ({ start: '', end: '', error });
  if (!fragment) return failure('请输入需要高亮的原文片段');
  const matches = [];
  for (let at = text.indexOf(fragment); at >= 0; at = text.indexOf(fragment, at + 1)) {
    if (highlightSurfaceForRange(text, at, at + fragment.length) === fragment) matches.push(at);
  }
  if (!matches.length) return failure('例句中未找到这个原文片段，请检查文字是否一致');
  const previous = String(startValue).trim() === '' ? null : Number(startValue);
  const start = matches.length === 1 ? matches[0] : matches.includes(previous) ? previous : null;
  if (start === null) return failure('原文片段出现多处，请填写对应起点以选择位置');
  return { start, end: start + fragment.length, error: '' };
}

export function validateHighlightRows(ja, rows) {
  const errors = []; const highlights = parseHighlightRows(rows); let previousEnd = -1; let previousGroup = -1; const seenGroups = new Set();
  highlights.forEach((item, index) => {
    const label = `第 ${index + 1} 行`;
    const raw = rows[index] ?? {};
    const groupBlank = String(raw.group ?? '').trim() === '';
    const startBlank = String(raw.start ?? '').trim() === '';
    const endBlank = String(raw.end ?? '').trim() === '';
    const groupValid = !groupBlank && Number.isInteger(item.group) && item.group >= 0;
    const startValid = !startBlank && Number.isInteger(item.start) && item.start >= 0;
    const endValid = !endBlank && Number.isInteger(item.end) && item.end >= 0;
    if (!groupValid) errors.push(groupBlank ? `${label}组号不能为空，且必须是大于等于 0 的整数` : `${label}组号必须是大于等于 0 的整数`);
    if (!startValid) errors.push(startBlank ? `${label}起点不能为空，且必须是大于等于 0 的整数` : `${label}起点必须是大于等于 0 的整数`);
    if (!endValid) errors.push(endBlank ? `${label}终点不能为空，且必须是大于等于 0 的整数` : `${label}终点必须是大于等于 0 的整数`);
    const actual = startValid && endValid ? highlightSurfaceForRange(ja, item.start, item.end) : undefined;
    if (actual === null) errors.push(`${label}范围无效：请检查 UTF-16 起点和终点`);
    else if (actual !== undefined) item.surface = actual;
    if (groupValid && previousGroup >= -1 && (item.group < previousGroup || item.group > previousGroup + 1)) errors.push(`${label}组号不连续：组 ${previousGroup} 后应为组 ${previousGroup} 或 ${previousGroup + 1}，不能直接使用组 ${item.group}`);
    if (groupValid && seenGroups.has(item.group) && item.group !== previousGroup) errors.push(`${label}组号顺序错误：同一组的片段必须相邻`);
    if (startValid && item.start < previousEnd) errors.push(`${label}范围与上一行重叠或倒序`);
    if (groupValid) { seenGroups.add(item.group); previousGroup = item.group; }
    if (endValid) previousEnd = Math.max(previousEnd, item.end);
  });
  return { highlights, errors };
}

export function renderHighlightDraftPreview(ja, rows) {
  const result = validateHighlightRows(ja, rows);
  if (result.errors.length) {
    const previewable = result.highlights.filter(item=>highlightSurfaceForRange(ja,item.start,item.end)!==null);
    const preview = previewable.length ? renderHighlightPreview({ ja, highlights: previewable }) : `<p class="highlight-preview invalid"><span lang="ja">${esc(ja)}</span></p>`;
    return `<div class="highlight-errors"><strong>高亮输入有误</strong><ul>${result.errors.map(error=>`<li>${esc(error)}</li>`).join('')}</ul></div>${preview}`;
  }
  return renderHighlightPreview({ ja, highlights: result.highlights });
}

export function renderSplitDraftSaveResult(createdCardIds, context = '') {
  if (!createdCardIds.length) return { shouldReload: true, disableSave: false, disableCardActions: false, html: '' };
  const query = context ? `?${context}` : '';
  const links = createdCardIds.map((id,index)=>`<a href="#/cards/${esc(id)}${esc(query)}">打开拆分卡片 ${index + 1}</a>`).join('');
  return { shouldReload: false, disableSave: true, disableCardActions: true, html: `<span>已拆分出 ${createdCardIds.length} 张独立卡片并保存。当前画面只用于核对拆分结果；请打开下面对应的新卡片保存或审核并生成后续，再到教材语法管理核对整体发布。</span><span class="split-card-links">${links}</span>` };
}

export function renderHighlightPreview(example = {}) {
  const ja = example.ja;
  const highlights = example.highlights ?? [];
  if (!ja) return '<p class="highlight-preview empty">没有日文例句</p>';
  if (!Array.isArray(highlights)) return `<p class="highlight-preview invalid"><strong>高亮范围无效</strong><span lang="ja">${esc(ja)}</span></p>`;
  let cursor = 0; let output = '';
  for (const item of highlights) {
    if (!item || !Number.isInteger(item.group) || item.group < 0 || !Number.isInteger(item.start) || !Number.isInteger(item.end) || item.start < cursor || item.end <= item.start || ja.slice(item.start, item.end) !== item.surface) {
      return `<p class="highlight-preview invalid"><strong>高亮范围无效</strong><span lang="ja">${esc(ja)}</span></p>`;
    }
    output += esc(ja.slice(cursor, item.start));
    output += `<mark data-highlight-group="${item.group}">${esc(item.surface)}</mark>`;
    cursor = item.end;
  }
  output += esc(ja.slice(cursor));
  return `<p class="highlight-preview" lang="ja">${output}</p>`;
}

export function renderHighlightRow(usageIndex, highlight = {}, rowIndex = 0) {
  if (!highlight || typeof highlight !== 'object') highlight = {};
  return `<div class="highlight-editor-row" data-highlight-row>
    <label>组<input data-highlight-field="group" type="number" min="0" value="${esc(highlight.group ?? 0)}"></label>
    <label>UTF-16 起点<input data-highlight-field="start" type="number" min="0" value="${esc(highlight.start ?? 0)}"></label>
    <label>UTF-16 终点<input data-highlight-field="end" type="number" min="1" value="${esc(highlight.end ?? 1)}"></label>
    <label>原文片段<input data-highlight-field="surface" value="${esc(highlight.surface)}" placeholder="输入例句中的文字"></label>
    <button type="button" data-remove-highlight="${usageIndex}-${rowIndex}">删除片段</button>
  </div>`;
}

function renderHighlightEditor(usageIndex, example = {}) {
  const raw = example?.highlights ?? [];
  const validShape = Array.isArray(raw) && raw.every(item=>item&&typeof item==='object');
  const rows = Array.isArray(raw) ? raw.filter(item=>item&&typeof item==='object').map(item=>{const actual=highlightSurfaceForRange(example?.ja,item.start,item.end);return actual===null?item:{...item,surface:actual};}) : [];
  const preview = validShape ? renderHighlightDraftPreview(example?.ja, rows) : renderHighlightPreview(example);
  return `<section class="highlight-editor"><h4>例句语法高亮</h4><div data-highlight-preview>${preview}</div><div data-highlight-rows>${rows.map((item,row)=>renderHighlightRow(usageIndex,item,row)).join('')}</div><button type="button" data-add-highlight="${usageIndex}">添加高亮片段</button></section>`;
}

export function renderUsageEditorCards(grammar, reading, variants, usages) {
  return `<section class="usage-card-switcher"><header class="usage-tabs-header"${usages.length<2?' hidden':''}><strong>知识卡片</strong><div class="usage-card-tabs" role="tablist" aria-label="选择知识卡片">${usages.map((_,index)=>`<button type="button" role="tab" data-usage-tab="${index}" id="usage-tab-${index}" aria-controls="usage-panel-${index}" aria-selected="${index===0}" tabindex="${index===0?0:-1}">${index+1}</button>`).join('')}</div><small data-usage-tab-count>共 ${usages.length} 张</small></header><div class="usage-editor-grid">${usages.map((usage, index) => `<article class="usage-editor-card" data-usage-index="${index}" id="usage-panel-${index}" role="tabpanel" aria-labelledby="usage-tab-${index}"${index?' hidden':''}>
    <div class="usage-card-header"><p class="usage-card-kicker">知识卡片 ${index + 1}</p><button type="button" class="remove-usage" data-remove-usage="${index}" ${usages.length===1?'disabled':''}>移除此用法</button></div>
    <h3 class="usage-card-grammar" lang="ja">${esc(grammar)}</h3>
    <p class="usage-card-reading" lang="ja">${esc(reading)}</p>
    <label>语法标题<input name="grammar-${index}" value="${esc(grammar)}"></label>
    <label>语法 reading<input name="reading-${index}" value="${esc(reading)}"><small class="reading-field-hint">只填写语法本身的读音，不包含“名词＋”“惯用句”等说明。</small></label>
    <label>变体（每行一项）<textarea name="variants-${index}">${esc((variants || []).join('\n'))}</textarea></label>
    <label>含义<textarea name="usage-${index}-meaning">${esc(usage.meaning)}</textarea></label>
    <label>接续<input name="usage-${index}-connection" value="${esc(usage.connection)}"></label>
    <label>固定搭配（每行一项）<textarea name="usage-${index}-collocations">${esc((usage.collocations || []).join('\n'))}</textarea></label>
    <label>日文例句<textarea name="usage-${index}-ja">${esc(usage.example?.ja)}</textarea></label>
    <label>例句 reading（选填）<textarea name="usage-${index}-reading" aria-describedby="example-reading-hint-${index}">${esc(usage.example?.reading)}</textarea><small id="example-reading-hint-${index}" class="reading-field-hint">选填，留空不影响审核。例句音频使用日文原文合成。</small></label>
    <label>中文翻译<textarea name="usage-${index}-zh">${esc(usage.example?.zh)}</textarea></label>
    ${renderHighlightEditor(index, usage.example)}
    <label>注意<textarea name="usage-${index}-notes">${esc(usage.notes)}</textarea></label>
  </article>`).join('')}</div></section>`;
}

export function renderExamInformation(frequency) {
  if(!frequency||typeof frequency!=='object'||Array.isArray(frequency))return '';
  const count=Number.isInteger(frequency.count)&&frequency.count>=0?frequency.count:null;
  const sources=Array.isArray(frequency.sources)?frequency.sources.filter(value=>typeof value==='string'&&value.trim()):[];
  if(count===null&&!sources.length)return '';
  return `<section class="exam-information"><h3>考试信息</h3><dl><dt>考过次数</dt><dd>${count===null?'未提供':`${count} 次`}</dd><dt>考试出处</dt><dd>${sources.length?sources.map(esc).join('<br>'):'未提供'}</dd></dl></section>`;
}

export function renderCompleteCardFields(card) {
  const usages = card.content?.usages || [];
  const source = card.source || {}; const review = card.review || {};
  return `<section class="audit"><h2>完整字段检查</h2>
    <dl><dt>卡片 ID</dt><dd>${shown(card.id)}</dd><dt>语法</dt><dd>${shown(card.content?.grammar)}</dd><dt>语法 reading</dt><dd>${shown(card.content?.reading)}</dd><dt>变体</dt><dd>${shown(card.content?.variants)}</dd></dl>
    ${usages.map((u, index) => `<article class="usage-audit"><h3>用法 ${index + 1}</h3><dl><dt>含义</dt><dd>${shown(u.meaning)}</dd><dt>接续</dt><dd>${shown(u.connection)}</dd><dt>固定搭配</dt><dd>${shown(u.collocations)}</dd><dt>日文例句</dt><dd>${shown(u.example?.ja)}</dd><dt>例句 reading</dt><dd>${shown(u.example?.reading)}</dd><dt>语法高亮</dt><dd>${renderHighlightPreview(u.example)}</dd><dt>中文翻译</dt><dd>${shown(u.example?.zh)}</dd><dt>注意</dt><dd>${shown(u.notes)}</dd></dl></article>`).join('')}
    <h3>来源信息</h3><dl>${['book_title','display','document_title','document_type','level','volume','lesson','page'].map(k => `<dt>${k}</dt><dd>${shown(source[k])}</dd>`).join('')}</dl>
    ${renderExamInformation(source.exam_frequency)}
    <h3>复核信息</h3><dl><dt>状态</dt><dd>${shown(review.status)}</dd><dt>问题</dt><dd>${review.issues?.length ? review.issues.map(issue => `<span class="review-problem">${esc(issue)}</span>`).join('') : '空值'}</dd><dt>提取方式</dt><dd>${shown(review.extraction_method)}</dd></dl></section>`;
}

export function renderSourceEditor(source = {}) {
  return `<section class="source-editor"><h2>来源与复核字段</h2><p>这些值保存在数据库草稿中；等级等字段即使不在学习卡正文显示，也会用于复核和导出。</p>
    <div class="source-editor-grid">
      <label>资料名称<input name="source-document-title" value="${esc(source.document_title)}"></label>
      <label>教材名称<input name="source-book-title" value="${esc(source.book_title || source.document_title || '')}" required></label>
      <label>资料类型<select name="source-document-type">${['ordinary_pdf','scanned_pdf','xmind'].map(v=>`<option value="${v}" ${source.document_type===v?'selected':''}>${v}</option>`).join('')}</select></label>
      <label>N 等级<select name="source-level"><option value="">空值</option>${['N1','N2','N3','N4','N5'].map(v=>`<option value="${v}" ${source.level===v?'selected':''}>${v}</option>`).join('')}</select></label>
      <label>册<input name="source-volume" value="${esc(source.volume)}"></label>
      <label>课<input name="source-lesson" value="${esc(source.lesson)}"></label>
      <label>印刷页码<input name="source-page" type="number" min="1" value="${esc(source.page)}"></label>
      <label class="source-display-field">来源显示文字<input name="source-display" value="${esc(source.display)}"></label>
    </div></section>`;
}

const SOURCE_JOB_STATUS = {queued:'等待处理',parsing:'正在解析',generating:'Dify 清洗中',validating:'正在校验',waiting_review:'等待人工核验',completed:'处理完成',failed:'处理失败',imported:'已导入'};
const batchMarkup = batch => `<article class="batch-row"><div><strong>${esc(batch.document_title || batch.filename)}</strong><span>${batch.kind==='processing'?'资料解析':batch.kind==='historical'?'历史导入':'JSON 导入'}</span>${batch.pdf_start ? `<span>PDF ${batch.pdf_start}–${batch.pdf_end} 页</span>` : ''}${batch.declared_level ? `<span>${esc(batch.declared_level)}</span>` : ''}${batch.lesson ? `<span>${esc(batch.lesson)}</span>` : ''}<span>${SOURCE_JOB_STATUS[batch.status] || esc(batch.status)}</span></div><div><span>${batch.card_count} 张卡</span><span>${batch.issue_count} 项问题</span>${batch.batch_id?`<a href="#/cards?batch=${batch.batch_id}">查看卡片</a><button class="danger" data-delete-batch="${batch.batch_id}">删除本批</button>`:''}</div></article>`;

export function renderSourceManagement(data) {
  const documents = data.documents || []; const loose = data.unattached_batches || [];
  return `<section class="source-list">${documents.map(document => `<article class="source-card source-board"><header><div><small>${esc(document.document_type)}</small><h2>${esc(document.title)}</h2><span>${document.file_versions.length} 个文件版本 · ${document.records.length} 条处理记录</span></div><strong>${document.card_count} 张有效卡片</strong></header><div class="batch-list">${document.records.map(batchMarkup).join('') || '<p>已上传，尚未创建处理任务</p>'}</div></article>`).join('')}${loose.length ? `<article class="source-card"><header><div><small>直接导入</small><h2>JSON 导入记录</h2></div></header><div class="batch-list">${loose.map(batchMarkup).join('')}</div></article>` : ''}${!documents.length&&!loose.length?'<div class="empty">还没有上传资料</div>':''}</section>`;
}

export function cardDeletionNavigation(queue, currentId, fallback = {}) {
  if (!queue?.ids?.includes(currentId)) {
    return { queue, destination: fallback.next || fallback.previous || null };
  }
  const index = queue.ids.indexOf(currentId);
  const destination = queue.ids[index + 1] || queue.ids[index - 1] || null;
  return { queue: { ...queue, ids: queue.ids.filter(id => id !== currentId) }, destination };
}
