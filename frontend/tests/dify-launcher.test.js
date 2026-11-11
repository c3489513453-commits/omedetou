import test from 'node:test';
import assert from 'node:assert/strict';
import { execFile } from 'node:child_process';
import { promisify } from 'node:util';
import { readFile } from 'node:fs/promises';

const run = promisify(execFile);
const powershell = `${process.env.SystemRoot}\\System32\\WindowsPowerShell\\v1.0\\powershell.exe`;

async function launchAttempt(exitCode, ready = false) {
  const script = await readFile(new URL('../../scripts/open-dify.ps1', import.meta.url), 'utf8');
  const loop = script.slice(script.indexOf('        for ($attempt = 1;'), script.indexOf('        if (-not $started)'));
  // Run the production retry/poll loop with real redirected child processes.
  // Only Docker, its UI and the readiness request are replaced.
  const harness = `
$ErrorActionPreference='Stop'
$script:calls=0; $started=$false; $dockerPath='fake-docker'; $composeRoot=$pwd
$logRoot=Join-Path $env:TEMP ([guid]::NewGuid().ToString())
New-Item -ItemType Directory -Path $logRoot | Out-Null
function Update-ServiceStartup { param($Message) }
function Test-DifyReady { return $${ready} }
function Start-Process {
 param($FilePath,$ArgumentList,$WorkingDirectory,$WindowStyle,$RedirectStandardOutput,$RedirectStandardError,[switch]$PassThru)
 $script:calls++
 Microsoft.PowerShell.Management\\Start-Process -FilePath $env:ComSpec -ArgumentList @('/d','/c','"ping -n 2 127.0.0.1 >nul & exit ${exitCode}"') -WindowStyle Hidden -RedirectStandardOutput ($RedirectStandardOutput+$script:calls) -RedirectStandardError ($RedirectStandardError+$script:calls) -PassThru
}
${loop}
@{started=$started; calls=$script:calls} | ConvertTo-Json -Compress
`;
  const encoded = Buffer.from(harness, 'utf16le').toString('base64');
  const { stdout } = await run(powershell, ['-NoProfile', '-ExecutionPolicy', 'Bypass', '-EncodedCommand', encoded], { windowsHide: true, timeout: 20000 });
  return JSON.parse(stdout.trim());
}

test('Dify launcher accepts a successful redirected process on Windows PowerShell 5', async () => {
  assert.deepEqual(await launchAttempt(0), { started: true, calls: 1 });
});

test('Dify launcher retries actual failures while the web app is unavailable', async () => {
  assert.deepEqual(await launchAttempt(7), { started: false, calls: 3 });
});

test('Dify launcher opens an already ready web app instead of reporting a startup failure', async () => {
  assert.deepEqual(await launchAttempt(7, true), { started: true, calls: 1 });
});
