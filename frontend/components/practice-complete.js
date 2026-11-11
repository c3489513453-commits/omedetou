import { icon } from './icons.js';
const escapeHtml = value => String(value).replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;').replaceAll('"', '&quot;').replaceAll("'", '&#039;');

export function renderPracticeComplete({ exitAction = 'exit', returnLabel = '返回首页' } = {}) {
  return `<main class="practice-shell practice-complete practice-complete--celebration">
    <section aria-labelledby="practice-complete-title">
      <div class="practice-complete__badge" aria-hidden="true"><span class="practice-complete__badge-inner"><span class="practice-complete__fireworks"></span></span><span class="practice-complete__sparkle">✦</span></div>
      <h1 id="practice-complete-title" lang="ja">練習は終わりました</h1>
      <p class="practice-complete__greeting" lang="ja">おめでどう</p>
      <p class="practice-complete__support" lang="ja">今日も一歩前へ。よく頑張りました！</p>
      <p class="practice-complete__signature" lang="ja">おめでどう · 合格への一歩</p>
    </section>
    <button type="button" class="practice-primary" data-action="${escapeHtml(exitAction)}">${escapeHtml(returnLabel)}</button>
  </main>`;
}


export function renderPracticeUnavailable({ message, completed = 0, total = 0 } = {}) {
  return `<main class="practice-shell practice-status practice-status--paused">
    <section aria-labelledby="practice-paused-title">
      <span class="practice-status__badge" aria-hidden="true">${icon('book')}</span>
      <h1 id="practice-paused-title">暂时无法继续学习</h1>
      <p class="practice-status__progress">本轮已完成 ${Number(completed) || 0} / ${Number(total) || 0} 条语法</p>
      <p class="practice-status__message" role="status">${escapeHtml(message || '当前练习内容暂未就绪，请稍后重新加载。')}</p>
    </section>
    <div class="practice-status__actions"><button type="button" class="practice-primary" data-action="exit">返回首页</button><button type="button" class="practice-secondary" data-reload>重新加载</button></div>
  </main>`;
}
