import { readCsrfCookie } from './account-api.js';
import { httpError } from './http-error.js';

export function createGrammarLibraryApi({ fetchImpl = globalThis.fetch } = {}) {
  async function request(path, body) {
    const response = await fetchImpl(`/api/learning/grammar-library${path}`, {
      method: body ? 'PUT' : 'GET', credentials: 'same-origin', cache: 'no-store',
      headers: { Accept: 'application/json', ...(body ? { 'Content-Type': 'application/json', 'X-CSRF-Token': readCsrfCookie() } : {}) },
      ...(body ? { body: JSON.stringify(body) } : {})
    });
    if (!response.ok) throw await httpError(response, '语法列表加载失败，请重试。');
    return response.json();
  }
  return { list: title => request(`?book_title=${encodeURIComponent(title)}`), favorite: (id, value) => request(`/${encodeURIComponent(id)}/favorite`, { favorite: value }) };
}
