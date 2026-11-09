const escape = value => String(value).replaceAll('&','&amp;').replaceAll('"','&quot;').replaceAll('<','&lt;').replaceAll('>','&gt;');

export function renderLearningProgress({ current = 0, total = 0, label = '学习进度' } = {}) {
  const maximum = Number.isFinite(total) ? Math.max(0,total) : 0;
  const value = Number.isFinite(current) ? Math.min(maximum,Math.max(0,current)) : 0;
  const percent = maximum ? value / maximum * 100 : 0;
  return `<div class="learning-progress" role="progressbar" aria-label="${escape(label)}" aria-valuenow="${value}" aria-valuemax="${maximum}" aria-valuemin="0" aria-valuetext="${value}/${maximum}"><span class="learning-progress__fill" style="width:${percent}%"></span><span class="learning-progress__value" aria-hidden="true">${value}/${maximum}</span></div>`;
}
