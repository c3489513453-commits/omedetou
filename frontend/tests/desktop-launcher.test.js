import test from "node:test";
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { execFile } from "node:child_process";
import { promisify } from "node:util";
import { fileURLToPath } from "node:url";

const launcherUrl = new URL("../../scripts/start-omedetou.ps1", import.meta.url);
const resolverUrl = new URL("../../scripts/resolve-node.ps1", import.meta.url);
const execFileAsync = promisify(execFile);

test("desktop launcher checks the real App and opens the device preview", async () => {
  const script = await readFile(launcherUrl, "utf8");

  assert.match(script, /\$frontendReadyUrl\s*=\s*"http:\/\/127\.0\.0\.1:4173\/frontend\/"/);
  assert.match(script, /\$frontendPreviewUrl\s*=\s*"http:\/\/127\.0\.0\.1:4173\/frontend\/device-preview\.html"/);
  assert.match(script, /Test-LocalPage -Url \$frontendReadyUrl/);
  assert.match(script, /Start-Process \$frontendPreviewUrl/);
  assert.doesNotMatch(script, /Start-Process \$frontendReadyUrl/);
  assert.match(script, /\$desktopLearningOrigin\s*=\s*\(\[Uri\]\$frontendReadyUrl\)\.GetLeftPart/);
  assert.match(script, /\$env:OMEDETOU_ADDITIONAL_PUBLIC_ORIGINS\s*=/);
});

test("desktop launcher resolves Codex bundled Node when PATH has no Node", async () => {
  const powershell = `${process.env.SystemRoot}\\System32\\WindowsPowerShell\\v1.0\\powershell.exe`;
  const { stdout } = await execFileAsync(
    powershell,
    ["-NoProfile", "-ExecutionPolicy", "Bypass", "-File", fileURLToPath(resolverUrl)],
    {
      env: {
        SystemRoot: process.env.SystemRoot,
        USERPROFILE: process.env.USERPROFILE,
        PATH: `${process.env.SystemRoot}\\System32`,
      },
      windowsHide: true,
    },
  );

  const resolvedNode = stdout.trim();
  assert.match(resolvedNode, /codex-runtimes[\\/]codex-primary-runtime[\\/]dependencies[\\/]node[\\/]bin[\\/]node\.exe$/i);
});
