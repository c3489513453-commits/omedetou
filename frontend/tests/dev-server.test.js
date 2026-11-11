import test from "node:test";
import assert from "node:assert/strict";
import { createServer } from "node:http";
import { mkdtemp, mkdir, rm, writeFile, symlink } from "node:fs/promises";
import { tmpdir } from "node:os";
import path from "node:path";
import { once } from "node:events";
import { fileURLToPath } from "node:url";

import { DEFAULT_PREVIEW_HOST, createDevServer } from "../dev-server.mjs";

test('serves the two answer feedback sounds as wav audio', async () => {
  const root=fileURLToPath(new URL('../../',import.meta.url)); const server=createDevServer({projectRoot:root});const port=await listen(server);
  try {
    for (const kind of ['correct','wrong']) {
      const response=await fetch(`http://127.0.0.1:${port}/frontend/assets/audio/answer-${kind}.wav`);
      assert.equal(response.status,200); assert.equal(response.headers.get('content-type'),'audio/wav');
      assert.ok((await response.arrayBuffer()).byteLength>1000);
    }
  } finally {await close(server);}
});

test("defaults_to_loopback_preview", () => {
  assert.equal(DEFAULT_PREVIEW_HOST, "127.0.0.1");
});

test('serves the integrated textbook and puzzle modules from both App roots', async () => {
  const projectRoot = fileURLToPath(new URL('../../', import.meta.url));
  const server = createDevServer({ projectRoot });
  const port = await listen(server);
  try {
    for (const prefix of ['', '/frontend']) {
      for (const asset of ['/data/textbooks.js', '/data/grammar-library.js', '/data/puzzle-preview.js', '/lib/puzzle-week.js', '/assets/rewards/puzzle-preview-2026-09.png']) {
        const response = await fetch(`http://127.0.0.1:${port}${prefix}${asset}`);
        assert.equal(response.status, 200, prefix + asset);
        assert.ok((await response.arrayBuffer()).byteLength > 0);
      }
    }
  } finally { await close(server); }
});

test('serves only the approved desktop device preview assets', async () => {
  const projectRoot = fileURLToPath(new URL('../../', import.meta.url));
  const server = createDevServer({ projectRoot });
  const port = await listen(server);
  try {
    for (const asset of [
      '/frontend/device-preview.html',
      '/frontend/device-preview.js',
      '/frontend/styles/device-preview.css'
    ]) {
      const response = await fetch(`http://127.0.0.1:${port}${asset}`);
      assert.equal(response.status, 200, asset);
      assert.ok((await response.arrayBuffer()).byteLength > 0);
    }

    const rejected = await fetch(`http://127.0.0.1:${port}/frontend/device-preview-secret.txt`);
    assert.equal(rejected.status, 404);
  } finally {
    await close(server);
  }
});

test('serves only the approved current theme lab assets', async () => {
  const projectRoot = fileURLToPath(new URL('../../', import.meta.url));
  const server = createDevServer({ projectRoot });
  const port = await listen(server);
  try {
    for (const asset of [
      '/frontend/theme-lab.html',
      '/frontend/theme-lab.js',
      '/frontend/lib/theme-lab.js',
      '/frontend/styles/theme-lab.css'
    ]) {
      const response = await fetch(`http://127.0.0.1:${port}${asset}`);
      assert.equal(response.status, 200, asset);
      assert.ok((await response.arrayBuffer()).byteLength > 0);
    }

    const rejected = await fetch(`http://127.0.0.1:${port}/frontend/theme-lab-secret.txt`);
    assert.equal(rejected.status, 404);
  } finally {
    await close(server);
  }
});

test('preview denies private APIs and files and serves the App at mail-link root', async () => {
  const root = await fixtureRoot();
  await mkdir(path.join(root, 'data/admin'), { recursive: true });
  await writeFile(path.join(root, 'data/admin/admin.sqlite3'), 'private');
  await writeFile(path.join(root, 'data/admin/private.png'), 'private');
  await mkdir(path.join(root, 'frontend/tests'));
  await writeFile(path.join(root, 'frontend/tests/private.js'), 'private');
  await symlink(path.join(root, 'data'), path.join(root, 'frontend/assets'), 'junction');
  await symlink(path.join(root, 'frontend/tests'), path.join(root, 'frontend/lib'), 'junction');
  let calls = 0;
  const backend = createServer((req, res) => { calls++; res.end('ok'); });
  const backendPort = await listen(backend);
  const server = createDevServer({ projectRoot: root, backendOrigin: `http://127.0.0.1:${backendPort}` });
  const port = await listen(server), base = `http://127.0.0.1:${port}`;
  try {
    for (const url of ['/api/users', '/api/dev-mail', '/api/cards', '/data/admin/admin.sqlite3', '/frontend/dev-server.mjs', '/frontend/tests/private.js', '/frontend/lib/private.js', '/frontend/assets/admin/admin.sqlite3', '/frontend/assets/admin/private.png', '/%ZZ', '/frontend/%2e%2e/data/admin/admin.sqlite3']) {
      const result = await fetch(base + url); assert.ok([400, 403, 404].includes(result.status), url);
    }
    assert.equal(calls, 0);
    for (const fragment of ['verify-email', 'reset-password', 'confirm-email-change']) {
      const response = await fetch(`${base}/#/${fragment}?token=test`);
      assert.equal(response.status, 200); assert.match(await response.text(), /card preview/);
    }
  } finally { await close(server); await close(backend); await rm(root, { recursive: true, force: true }); }
});

test('proxy preserves Origin, CSRF and cookies and never grants cross-origin access', async () => {
  const backend = createServer((req, res) => {
    assert.equal(req.headers.origin, 'https://untrusted.example');
    assert.equal(req.headers['x-csrf-token'], 'csrf');
    assert.equal(req.headers.cookie, 'omedetou_session=session');
    res.writeHead(403, { 'content-type': 'application/json' }); res.end('{"code":"csrf_failed"}');
  });
  const backendPort = await listen(backend), root = await fixtureRoot();
  const server = createDevServer({ projectRoot: root, backendOrigin: `http://127.0.0.1:${backendPort}` });
  const port = await listen(server);
  try {
    const response = await fetch(`http://127.0.0.1:${port}/api/me/preferences`, { method: 'PATCH', headers: { Origin: 'https://untrusted.example', 'X-CSRF-Token': 'csrf', Cookie: 'omedetou_session=session' }, body: '{}' });
    assert.equal(response.status, 403); assert.equal(response.headers.get('access-control-allow-origin'), null);
    assert.deepEqual(await response.json(), { code: 'csrf_failed' });
  } finally { await close(server); await close(backend); await rm(root, { recursive: true, force: true }); }
});

async function listen(server) {
  server.listen(0, "127.0.0.1");
  await once(server, "listening");
  return server.address().port;
}

async function close(server) {
  if (!server.listening) return;
  server.close();
  await once(server, "close");
}

async function fixtureRoot() {
  const root = await mkdtemp(path.join(tmpdir(), "omedetou-dev-server-"));
  await mkdir(path.join(root, "frontend"));
  await writeFile(path.join(root, "frontend", "index.html"), "<main>card preview</main>", "utf8");
  return root;
}

test("serves_the_existing_frontend_without_rewriting_it", async () => {
  const root = await fixtureRoot();
  const server = createDevServer({ projectRoot: root, backendOrigin: "http://127.0.0.1:1" });
  const port = await listen(server);

  try {
    const response = await fetch(`http://127.0.0.1:${port}/frontend/`);
    assert.equal(response.status, 200);
    assert.equal(await response.text(), "<main>card preview</main>");
  } finally {
    await close(server);
    await rm(root, { recursive: true, force: true });
  }
});

test("proxies_relative_api_paths_and_preserves_success_responses", async () => {
  let receivedUrl = null;
  const backend = createServer((request, response) => {
    receivedUrl = request.url;
    response.writeHead(200, { "content-type": "application/json" });
    response.end('{"schema_version":"1.1","cards":[]}');
  });
  const backendPort = await listen(backend);
  const root = await fixtureRoot();
  const server = createDevServer({
    projectRoot: root,
    backendOrigin: `http://127.0.0.1:${backendPort}`
  });
  const port = await listen(server);

  try {
    const response = await fetch(`http://127.0.0.1:${port}/api/learning/cards?limit=10`);
    assert.equal(response.status, 200);
    assert.equal(response.headers.get("content-type"), "application/json");
    assert.equal(receivedUrl, "/api/learning/cards?limit=10");
    assert.deepEqual(await response.json(), { schema_version: "1.1", cards: [] });
  } finally {
    await close(server);
    await close(backend);
    await rm(root, { recursive: true, force: true });
  }
});

test("preserves_backend_http_errors", async () => {
  const backend = createServer((_request, response) => {
    response.writeHead(503, { "content-type": "application/json" });
    response.end('{"detail":"temporarily unavailable"}');
  });
  const backendPort = await listen(backend);
  const root = await fixtureRoot();
  const server = createDevServer({
    projectRoot: root,
    backendOrigin: `http://127.0.0.1:${backendPort}`
  });
  const port = await listen(server);

  try {
    const response = await fetch(`http://127.0.0.1:${port}/api/learning/cards`);
    assert.equal(response.status, 503);
    assert.deepEqual(await response.json(), { detail: "temporarily unavailable" });
  } finally {
    await close(server);
    await close(backend);
    await rm(root, { recursive: true, force: true });
  }
});

test("returns_502_when_the_backend_is_not_running", async () => {
  const unavailable = createServer();
  const unavailablePort = await listen(unavailable);
  await close(unavailable);
  const root = await fixtureRoot();
  const server = createDevServer({
    projectRoot: root,
    backendOrigin: `http://127.0.0.1:${unavailablePort}`
  });
  const port = await listen(server);

  try {
    const response = await fetch(`http://127.0.0.1:${port}/api/learning/cards`);
    assert.equal(response.status, 502);
    assert.deepEqual(await response.json(), { error: "learning_api_unavailable" });
  } finally {
    await close(server);
    await rm(root, { recursive: true, force: true });
  }
});


test('proxies meaning answer and wrong checkpoints with encoded usage ids while rejecting other colon paths', async () => {
  const { createPracticeProgressClient } = await import('../data/practice-progress.js');
  const received = [];
  const backend = createServer((request, response) => {
    let body = '';
    request.on('data', chunk => { body += chunk; });
    request.on('end', () => {
      received.push({ url: request.url, body: JSON.parse(body), csrf: request.headers['x-csrf-token'] });
      response.writeHead(200, { 'content-type': 'application/json' });
      response.end('{"status":"completed"}');
    });
  });
  const backendPort = await listen(backend);
  const server = createDevServer({ projectRoot: fileURLToPath(new URL('../../', import.meta.url)), backendOrigin: `http://127.0.0.1:${backendPort}` });
  const port = await listen(server);
  const client = createPracticeProgressClient((url, options) => fetch(`http://127.0.0.1:${port}${url}`, options), () => 'omedetou_csrf=csrf-test');
  const session = '0123456789abcdef0123456789abcdef';
  const question = 'card_0123456789ab::0';
  try {
    await client.completeQuestion(session, question, true);
    await client.recordWrong(session, question);
    assert.equal(received.length, 2);
    assert.match(received[0].url, /card_0123456789ab%3A%3A0\/complete$/);
    assert.deepEqual(received[0].body, { is_correct: true });
    assert.equal(received[0].csrf, 'csrf-test');
    assert.match(received[1].url, /%3A%3A0\/wrong$/);
    for (const pathname of ['/frontend/C:/secret', '/api/learning/cards:secret', `/api/learning/practice/sessions/${session}/questions/card_x::0/complete`]) {
      assert.equal((await fetch(`http://127.0.0.1:${port}${pathname}`)).status, 400);
    }
    assert.equal(received.length, 2);
  } finally { await close(server); await close(backend); }
});
