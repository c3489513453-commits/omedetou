import { httpError } from './http-error.js';
import { readCsrfCookie } from './account-api.js';

export function createTextbookApi({ fetchImpl = globalThis.fetch, readCookie = () => globalThis.document?.cookie ?? '' } = {}) {
  async function request(path = '', method = 'GET', payload, key) {
    const multipart = payload instanceof FormData;
    const headers = { Accept: 'application/json' };
    if (payload !== undefined && !multipart) headers['Content-Type'] = 'application/json';
    if (method !== 'GET') {
      const csrf = readCsrfCookie(readCookie());
      if (csrf) headers['X-CSRF-Token'] = csrf;
      if (key) headers['Idempotency-Key'] = key;
    }
    let response;
    try { response = await fetchImpl(`/api/learning/textbooks${path}`, { method, credentials: 'same-origin', cache: 'no-store', headers, ...(payload === undefined ? {} : { body: multipart ? payload : JSON.stringify(payload) }) }); }
    catch { throw Object.assign(new Error('网络连接失败，请重试。'), { code: 'network_error', status: 0 }); }
    if (!response.ok) throw await httpError(response, '教材操作失败，请重试。');
    return response.json();
  }
  return Object.freeze({
    list: () => request(),
    select: id => request('/selection', 'POST', { textbook_id: id }),
    savePlan: (id, dailyGoal) => request(`/${encodeURIComponent(id)}/plan`, 'PUT', { daily_goal: dailyGoal }),
    setMaterialLevel: (id, materialId, level, version) => request(`/${encodeURIComponent(id)}/materials/${encodeURIComponent(materialId)}`, 'PATCH', { level, expected_version: version }),
    removeMaterial: (id, materialId, version) => request(`/${encodeURIComponent(id)}/materials/${encodeURIComponent(materialId)}`, 'DELETE', { expected_version: version }),
    append: (id, files, key, level = '') => {
      const form = new FormData();
      if (Array.isArray(level)) form.append('material_levels', JSON.stringify(level));
      else form.append('material_level', level);
      for (const file of files) form.append('files', file);
      return request(`/${encodeURIComponent(id)}/materials`, 'POST', form, key);
    },
    upload: async (draft, key) => {
      const form = new FormData();
      for (const field of ['name', 'description', 'color']) form.append(field, draft[field] ?? '');
      form.append('levels', JSON.stringify(draft.levels ?? []));
      if (Array.isArray(draft.file_levels)) form.append('material_levels', JSON.stringify(draft.file_levels));
      else form.append('material_level', draft.material_level ?? '');
      for (const file of draft.files) form.append('files', file);
      try {
        return await request('', 'POST', form, key);
      } catch (error) {
        if (error.code === 'network_error') {
          // Best effort only: a fully offline browser cannot report its failure yet.
          void request('/upload-failures', 'POST', {
            textbook_name: String(draft.name ?? '').slice(0, 512),
            upload_key: key?.slice(0, 128),
            files: draft.files.slice(0, 20).map(file => ({ filename: file.name.slice(0, 255), size_bytes: file.size }))
          }).catch(() => {});
        }
        throw error;
      }
    }
  });
}

export const learningBookFromTextbook = book => ({ ...book, display: book.scope_title, title: book.title, levels: book.levels ?? [] });
