import { mkdir, copyFile, rm, writeFile, readFile } from 'node:fs/promises';
import assert from 'node:assert/strict';
import { fileURLToPath } from 'node:url';
import { resolve } from 'node:path';
const root = fileURLToPath(new URL('../', import.meta.url));
const source = p => resolve(root,p);
await rm('dist',{recursive:true,force:true});
for(const path of ['src','docs','live','live-assets','api']) await mkdir('dist/'+path,{recursive:true});
for(const file of ['index.html','src/style.css','src/app.mjs','src/core.mjs','docs/research.md','docs/architecture.md','docs/demo.md','docs/live.md']) await copyFile(source(file),'dist/'+file);
await mkdir('dist/live-assets/vendor',{recursive:true});
await copyFile(source('live/live.css'),'dist/live-assets/live.css');
await copyFile(source('node_modules/livekit-client/dist/livekit-client.umd.js'),'dist/live-assets/vendor/livekit-client.umd.js');
const live = (await readFile(source('live/index.html'),'utf8'))
  .replace('Checking configuration…','Live inference is not connected to this public preview. Use the private GPU worker setup.')
  .replace('Connect to a configured live model. No simulated video is shown.','This hosted preview does not have a connected GPU or avatar service. No simulated video is shown.');
assert(live.includes('src="/live-assets/live.mjs"'));
assert(live.includes('src="/live-assets/vendor/livekit-client.umd.js"'));
await writeFile('dist/live/index.html',live);
await copyFile(source('live/live.mjs'),'dist/live-assets/live.mjs');
await writeFile('dist/api/status.json',JSON.stringify({configured:false,mode:'static-preview'}));
console.log('Static preview built. Consent controls work; live calls require the private API and worker. No credentials or worker code included.');
