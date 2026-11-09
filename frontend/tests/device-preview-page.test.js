import test from "node:test";
import assert from "node:assert/strict";
import { createServer } from "node:http";
import { once } from "node:events";
import { fileURLToPath } from "node:url";

import { createDevServer } from "../dev-server.mjs";

test("desktop preview serves a real App frame with one device selector", async () => {
  const projectRoot = fileURLToPath(new URL("../../", import.meta.url));
  const server = createDevServer({ projectRoot });
  server.listen(0, "127.0.0.1");
  await once(server, "listening");

  try {
    const origin = `http://127.0.0.1:${server.address().port}`;
    const response = await fetch(`${origin}/frontend/device-preview.html`);
    assert.equal(response.status, 200);

    const html = await response.text();
    assert.equal((html.match(/id="device-select"/g) ?? []).length, 1);
    assert.match(html, /id="device-dimensions"/);
    assert.match(html, /id="device-frame"[^>]+src="\.\/"/);
    assert.match(html, /styles\/device-preview\.css/);
    assert.match(html, /src="\.\/device-preview\.js"/);
    assert.doesNotMatch(html, /landscape|横屏|旋转/iu);
  } finally {
    server.close();
    await once(server, "close");
  }
});

test("desktop preview publishes its controller and styles through the real server", async () => {
  const projectRoot = fileURLToPath(new URL("../../", import.meta.url));
  const server = createDevServer({ projectRoot });
  server.listen(0, "127.0.0.1");
  await once(server, "listening");

  try {
    const origin = `http://127.0.0.1:${server.address().port}`;
    const [script, stylesheet] = await Promise.all([
      fetch(`${origin}/frontend/device-preview.js`),
      fetch(`${origin}/frontend/styles/device-preview.css`)
    ]);
    assert.equal(script.status, 200);
    assert.equal(script.headers.get("content-type"), "text/javascript; charset=utf-8");
    assert.equal(stylesheet.status, 200);
    assert.equal(stylesheet.headers.get("content-type"), "text/css; charset=utf-8");
  } finally {
    server.close();
    await once(server, "close");
  }
});
