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
