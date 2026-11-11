const escapeHtml = value => String(value).replace(/[&<>"']/g, char => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[char]));
const formatted = payload => JSON.stringify(payload, null, 2);

export function renderCardJsonPreview(payload) {
  return `<details class="card-json-panel" open><summary>卡片 JSON</summary><div class="card-json-toolbar"><small>已保存的草稿</small><button type="button" data-copy-card-json>复制 JSON</button></div><textarea data-card-json readonly spellcheck="false" aria-label="完整草稿 JSON">${escapeHtml(formatted(payload))}</textarea><p data-card-json-message role="status"></p></details>`;
}

export function bindCardJsonPreview(root, payload, {copy = text => navigator.clipboard.writeText(text)} = {}) {
  const viewer = root.querySelector('[data-card-json]');
  const button = root.querySelector('[data-copy-card-json]');
  const message = root.querySelector('[data-card-json-message]');
  const update = value => { viewer.value = formatted(value); message.textContent = ''; };
  update(payload);
  button.addEventListener('click', async () => {
    if (button.disabled) return;
    button.disabled = true;
    try { await copy(viewer.value); message.textContent = '已复制 JSON'; }
    catch { viewer.focus(); viewer.select(); message.textContent = '请使用 Ctrl+C 或系统复制菜单手动复制。'; }
    finally { button.disabled = false; }
  });
  return {update};
}
