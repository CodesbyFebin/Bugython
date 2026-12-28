// Install the exact standalone pnpm archive without running bundled npm.
// The existing npm lock remains authoritative for package identities.
import { readFileSync, writeFileSync, mkdirSync, mkdtempSync, rmSync, symlinkSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { execFileSync } from 'node:child_process';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import assert from 'node:assert/strict';

function verifyLocks() {
  const npm = JSON.parse(readFileSync('package-lock.json', 'utf8')).packages;
  const expected = new Set(Object.entries(npm).filter(([k]) => k).map(([k,v]) => {
    assert(v.integrity, 'Missing npm integrity: ' + k);
    return k.split('node_modules/').at(-1) + '@' + v.version + ' ' + v.integrity;
  }));
  // The pinned pnpm version emits a canonical indent-based packages section.
  // Reject unfamiliar layout, missing integrity and every extra package.
  const source = readFileSync('pnpm-lock.yaml', 'utf8');
  const match = source.match(/^packages:\n([\s\S]*?)^snapshots:\n/m);
  assert(match, 'Missing lock package section');
  const seen = new Set();
  let key;
  for (const line of match[1].split('\n')) {
    const m = line.match(/^  (\S.*):$/);
    if (m) {
      assert(!key, 'Missing integrity for ' + key);
      key = m[1].replace(/^'|'$/g, '');
      continue;
    }
    const i = line.match(/^    resolution: \{integrity: (sha512-[A-Za-z0-9+/=]+)\}$/);
    if (i) {
      assert(key, 'Unexpected package resolution');
      const identity = key + ' ' + i[1];
      assert(expected.has(identity) && !seen.has(identity), 'Unexpected package: ' + key);
      seen.add(identity);
      key = undefined;
    }
  }
  assert(!key && seen.size === expected.size, 'Incomplete lock identities');
  console.log('Both lockfiles bind identical package name/version/integrity sets:', seen.size);
}

async function installPnpm() {
  const pins = JSON.parse(readFileSync('/web/container-build-tools.json','utf8'));
  assert.equal(pins.schema, 'bugython.container-build-tools.v1');
  const architecture = 'linux-' + process.arch + '-musl';
  const pin = pins.pnpm[architecture];
  assert(pin && pin.url.startsWith('https://registry.npmjs.org/@pnpm/exe.'), 'Unsupported build architecture');
  const response = await fetch(pin.url, { redirect: 'error', signal: AbortSignal.timeout(120000) });
  assert(response.ok, 'Package download failed');
  const bytes = Buffer.from(await response.arrayBuffer());
  assert(bytes.length < 100 * 1024 * 1024, 'Oversized pnpm archive');
  assert.equal('sha512-' + createHash('sha512').update(bytes).digest('base64'), pin.integrity);
  const temp = mkdtempSync(join(tmpdir(), 'bugython-pnpm-'));
  try {
    const archive = join(temp, 'pnpm.tgz');
    writeFileSync(archive, bytes);
    mkdirSync('/opt/bugython-pnpm', { recursive: true });
    execFileSync('tar', ['-xzf', archive, '-C', '/opt/bugython-pnpm']);
    symlinkSync('/opt/bugython-pnpm/package/pnpm', '/usr/local/bin/pnpm');
    assert.equal(execFileSync('/usr/local/bin/pnpm',['--version'], {encoding:'utf8'}).trim(),pins.pnpm.version);
  } finally { rmSync(temp,{recursive:true,force:true}); }
}

verifyLocks();
if (process.argv.includes('--install')) await installPnpm();
