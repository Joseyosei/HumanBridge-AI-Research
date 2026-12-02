import { mkdir, copyFile, rm, writeFile, readFile, access } from 'node:fs/promises';
import { spawnSync } from 'node:child_process';
import assert from 'node:assert/strict';
import { fileURLToPath } from 'node:url';
import { resolve } from 'node:path';
const root = fileURLToPath(new URL('../', import.meta.url));
const source = p => resolve(root,p);
await rm('dist',{recursive:true,force:true});
for(const path of ['src','docs','live','live-assets']) await mkdir('dist/'+path,{recursive:true});
for(const file of ['index.html','src/style.css','src/motion.css','src/features.css','src/app.mjs','src/core.mjs','docs/research.md','docs/architecture.md','docs/demo.md','docs/live.md']) await copyFile(source(file),'dist/'+file);
await mkdir('dist/live-assets/vendor',{recursive:true});
await copyFile(source('live/live.css'),'dist/live-assets/live.css');
const liveKitSdk = source('node_modules/livekit-client/dist/livekit-client.umd.js');
try {
  await access(liveKitSdk);
} catch (error) {
  if (error.code !== 'ENOENT') throw error;
  console.log('LiveKit browser SDK is missing; installing the locked npm dependencies.');
  const command = process.platform === 'win32' ? (process.env.ComSpec || 'cmd.exe') : 'npm';
  const args = process.platform === 'win32' ? ['/d','/s','/c','npm ci'] : ['ci'];
  const install = spawnSync(command,args,{cwd:root,stdio:'inherit'});
  if (install.error) throw install.error;
  if (install.status !== 0) throw new Error(`npm ci exited with status ${install.status}`);
  await access(liveKitSdk);
}
await copyFile(liveKitSdk,'dist/live-assets/vendor/livekit-client.umd.js');
for (const endpoint of ['api/status.py','api/join.py','api/events.py','api/transcribe.py']) {
  await access(source(endpoint));
}
const live = (await readFile(source('live/index.html'),'utf8'))
  .replace('Checking configurationÃ¢â‚¬Â¦','Checking configurationâ€¦');
assert(live.includes('src="/live-assets/live.mjs"'));
assert(live.includes('src="/live-assets/vendor/livekit-client.umd.js"'));
await writeFile('dist/live/index.html',live);
await copyFile(source('live/live.mjs'),'dist/live-assets/live.mjs');
console.log('Web assets built. Vercel serves API functions from api/*.py; credentials and the GPU worker are not included in the static bundle.');

