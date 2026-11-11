import { createServer, request as httpRequest } from "node:http";
import { readFile, realpath } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";

const MIME_TYPES = new Map([
  [".css", "text/css; charset=utf-8"],
  [".html", "text/html; charset=utf-8"],
  [".js", "text/javascript; charset=utf-8"],
  [".json", "application/json; charset=utf-8"],
  [".mjs", "text/javascript; charset=utf-8"],
  [".svg", "image/svg+xml"],
  [".png", "image/png"],
  [".webp", "image/webp"],
  [".wav", "audio/wav"],
  [".ttf", "font/ttf"]
]);

export const DEFAULT_PREVIEW_HOST = "127.0.0.1";

function sendJson(response, status, body) {
  response.writeHead(status, { "content-type": "application/json; charset=utf-8" });
  response.end(JSON.stringify(body));
}

function proxyRequest(request, response, backendOrigin) {
  const target = new URL(request.url, backendOrigin);
  const headers = { ...request.headers, host: target.host };
  const upstream = httpRequest(target, { method: request.method, headers }, (upstreamResponse) => {
    response.writeHead(upstreamResponse.statusCode ?? 502, upstreamResponse.headers);
    upstreamResponse.pipe(response);
  });

  upstream.on("error", () => {
    if (!response.headersSent) {
      sendJson(response, 502, { error: "learning_api_unavailable" });
    } else {
      response.destroy();
    }
  });
  request.pipe(upstream);
}

function isApprovedAsset(candidate) {
  return /^(index\.html|app\.js|device-preview\.(?:html|js)|theme-lab\.(?:html|js)|meaning-practice(?:-app\.js|-entry\.js|\.html))$/.test(candidate)
    || /^(components|lib)\/[a-z0-9-]+\.js$/.test(candidate)
    || /^data\/(account-api|connection-exercises|grammar-library|http-error|learning-cards|practice-progress|puzzle-rewards|puzzle-preview|textbooks)\.js$/.test(candidate)
    || /^styles\/[a-z0-9-]+\.css$/.test(candidate)
    || /^assets\/audio\/answer-(correct|wrong)\.wav$/.test(candidate)
    || /^assets\/[a-zA-Z0-9_\/-]+\.(ttf|svg|png|webp)$/.test(candidate);
}

async function serveStatic(request, response, projectRoot, decodedPath) {
  const relativePath = decodedPath.replace(/^\/(?:frontend\/)?/, "");
  const candidate = relativePath.endsWith("/") ? `${relativePath}index.html` : relativePath;
  const approved = candidate || 'index.html';
  if (!['GET', 'HEAD'].includes(request.method) || !isApprovedAsset(approved)) {
    sendJson(response, 404, { error: "not_found" });
    return;
  }
  try {
    const root = await realpath(path.join(projectRoot, 'frontend'));
    const filePath = await realpath(path.resolve(root, approved));
    const relative = path.relative(root, filePath);
    if (relative.startsWith('..') || path.isAbsolute(relative) || !isApprovedAsset(relative.split(path.sep).join('/'))) { sendJson(response, 404, { error: 'not_found' }); return; }
    const body = await readFile(filePath);
    response.writeHead(200, {
      "content-type": MIME_TYPES.get(path.extname(filePath).toLowerCase()) ?? "application/octet-stream",
      "cache-control": "no-store"
    });
    response.end(request.method === 'HEAD' ? undefined : body);
  } catch (error) {
    if (error?.code === "ENOENT" || error?.code === "EISDIR") {
      sendJson(response, 404, { error: "not_found" });
      return;
    }
    sendJson(response, 500, { error: "static_file_error" });
  }
}

export function createDevServer({ projectRoot, backendOrigin = "http://127.0.0.1:8766" }) {
  const resolvedRoot = path.resolve(projectRoot);
  return createServer((request, response) => {
    let pathname;
    try { pathname = decodeURIComponent(request.url.split('?')[0]); } catch { sendJson(response, 400, { error: 'invalid_path' }); return; }
    // Meaning question identifiers carry a usage index (card_<id>::<index>).
    const meaningAnswerPath = /^\/api\/learning\/practice\/sessions\/[a-f0-9]{32}\/questions\/card_[a-f0-9]+::[0-9]+\/(?:complete|wrong)$/.test(pathname);
    if (!pathname.startsWith('/') || /[\\\x00-\x1f%]/.test(pathname) || pathname.split('/').some(part => part === '.' || part === '..' || (part.includes(':') && !meaningAnswerPath))) {
      sendJson(response, 400, { error: 'invalid_path' }); return;
    }
    if (pathname.startsWith('/api/')) {
      if (!(pathname === '/api/me' || /^\/api\/(auth|me|learning)\//.test(pathname) || /^\/api\/audio\/public\//.test(pathname))) {
        sendJson(response, 404, { error: 'not_found' }); return;
      }
      proxyRequest(request, response, backendOrigin);
      return;
    }
    void serveStatic(request, response, resolvedRoot, pathname);
  });
}

const currentFile = fileURLToPath(import.meta.url);
const isEntryPoint = process.argv[1] && path.resolve(process.argv[1]) === currentFile;

if (isEntryPoint) {
  const projectRoot = path.resolve(path.dirname(currentFile), "..");
  const server = createDevServer({ projectRoot });
  server.listen(4173, DEFAULT_PREVIEW_HOST, () => {
    console.log("Frontend preview: http://127.0.0.1:4173/");
    console.log("Learner API proxy -> http://127.0.0.1:8766 (admin stays separate)");
  });
}
