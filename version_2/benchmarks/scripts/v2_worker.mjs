// Actual V2 modules, measured inside Node; IPC/startup never enters timings.
import readline from 'node:readline';
import fs from 'node:fs';
import { performance } from 'node:perf_hooks';
import { newRoot, wrapRoot, unwrapRoot } from '../../frontend/src/security/rootKey.js';
import { sitePassword } from '../../frontend/src/security/siteDerivation.js';
import { DEFAULT_POLICY } from '../../frontend/src/security/passwordFormatter.js';
import { random, b64, wipe } from '../../frontend/src/security/bytes.js';

const config = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const hashWasmVersion = JSON.parse(fs.readFileSync(new URL('../../frontend/node_modules/hash-wasm/package.json', import.meta.url), 'utf8')).version;
const input = config.synthetic_inputs;
const salt = new Uint8Array(Buffer.from(input.auth_salt_hex, 'hex'));
const root = newRoot(), device = random(32), uid = 'synthetic-benchmark-only';
const wrapper = await wrapRoot(root, input.master_password, salt, device, uid, 'secure');
const accounts = Array.from({length: Math.max(...config.session_password_counts)}, (_, i) => ({account_id:b64(new Uint8Array(16).fill(i+1)), revision:0, derivation_version:1, format_version:1}));
const policy = {...DEFAULT_POLICY, length:input.password_length};
async function run(operation, count) {
  if (operation === 'v2_unlock') {
    const opened = await unwrapRoot(wrapper, input.master_password, salt, device, uid, 'secure');
    wipe(opened);
  } else if (operation === 'v2_generation') {
    await sitePassword(root, accounts[0], policy); // returned string discarded, never logged/persisted
  } else if (operation === 'v2_session') {
    const opened = await unwrapRoot(wrapper, input.master_password, salt, device, uid, 'secure');
    try { for (let i=0; i<count; i++) await sitePassword(opened, accounts[i], policy); }
    finally { wipe(opened); }
  } else throw Error('Unknown benchmark operation');
}
const lines = readline.createInterface({input:process.stdin, crlfDelay:Infinity});
process.stdout.write(JSON.stringify({ready:true, node:process.version, argon2_library:'hash-wasm', argon2_library_version:hashWasmVersion, timer:'process.hrtime.bigint', time_origin:performance.timeOrigin})+'\n');
for await (const line of lines) {
  try {
    const {operation,count=1,warmup_runs,measured_runs} = JSON.parse(line);
    const rows=[];
    for (let i=-warmup_runs; i<measured_runs; i++) {
      const timestamp=new Date().toISOString(), start=process.hrtime.bigint();
      await run(operation,count);
      const duration_ms=Number(process.hrtime.bigint()-start)/1e6;
      rows.push({timestamp, duration_ms, run_number:i<0 ? i+warmup_runs+1 : i+1, phase:i<0?'warmup':'measured'});
    }
    process.stdout.write(JSON.stringify({rows})+'\n');
  } catch { process.stdout.write(JSON.stringify({error:'Actual V2 benchmark failed; no secret values emitted'})+'\n'); process.exitCode=1; break; }
}
wipe(root,device,salt);
