import test from 'node:test';
import assert from 'node:assert/strict';
import { createTextbookApi } from '../data/textbooks.js';

test('upload network failures report metadata only and preserve the retryable error', async () => {
  const calls = [];
  const api = createTextbookApi({ readCookie: () => '', fetchImpl: async (url, options) => {
    calls.push({ url, options });
    if (url === '/api/learning/textbooks') throw Error('offline');
    return { ok: true, json: async () => ({ id: 'report' }) };
  } });
  const file = new File(['private content'], 'notes.pdf', { type: 'application/pdf' });
  await assert.rejects(api.upload({ name: '私有教材', files: [file] }, 'key'), error => error.code === 'network_error');
  assert.equal(calls.length, 2);
  assert.equal(calls[1].url, '/api/learning/textbooks/upload-failures');
  assert.deepEqual(JSON.parse(calls[1].options.body), {
    textbook_name: '私有教材', upload_key: 'key', files: [{ filename: 'notes.pdf', size_bytes: file.size }]
  });
  assert.doesNotMatch(calls[1].options.body, /private content/);
});
