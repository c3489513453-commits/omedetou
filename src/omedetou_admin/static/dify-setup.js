export function bindDifySetup(form, api, path) {
  if (!form) return;
  form.addEventListener('submit', async event => {
    event.preventDefault();
    const section = form.closest('.dify-setup');
    const message = section.querySelector('[role="status"]');
    const button = form.querySelector('button[type="submit"]');
    if (button.disabled) return;
    button.disabled = true;
    button.textContent = '正在检测…';
    message.textContent = '正在保存并检测连接，请稍候…';
    try {
      const state = await api(path, { method:'PUT', body:JSON.stringify({api_key:new FormData(form).get('api_key')}) });
      const connected = Boolean(state.configured && state.reachable);
      const status = section.querySelector('[data-dify-connection-status]');
      if (status) status.textContent = state.configured ? connected ? '密钥已保存 · Dify 已连接' : '密钥已保存 · 暂时无法连接 Dify' : '尚未配置 Dify';
      message.textContent = state.configured ? connected ? '保存成功，连接检测通过。' : '密钥已保存，但连接检测未通过。请检查 Dify 是否启动、工作流是否发布及密钥是否正确。' : '未能确认密钥已保存，请重试。';
      if (state.configured) form.reset();
    } catch (error) {
      message.textContent = `保存或检测失败：${error.message}`;
    } finally {
      button.disabled = false;
      button.textContent = '保存并检测';
    }
  });
}
