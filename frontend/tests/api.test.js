import test from 'node:test';
import assert from 'node:assert/strict';

import { api } from '../../src/omedetou_admin/static/api.js';

test('multipart upload lets fetch create its own content type boundary', async () => {
  const originalFetch = globalThis.fetch;
  let captured;
  globalThis.fetch = async (path, options) => {
    captured = { path, options };
    return { ok: true, json: async () => ({ imported: 1, issues: 0, conflicts: 0 }) };
  };

  try {
    const body = new FormData();
    body.append('allow_candidate', 'true');
    await api('/api/imports/json', { method: 'POST', body });
    assert.equal(captured.path, '/api/imports/json');
    assert.equal(captured.options.headers['Content-Type'], undefined);
  } finally {
    globalThis.fetch = originalFetch;
  }
});
