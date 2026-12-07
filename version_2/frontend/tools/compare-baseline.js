import { spawnSync } from 'node:child_process';
import path from 'node:path';
import { newRoot, fingerprint, wrapRoot, unwrapRoot } from '../src/security/rootKey.js';
import { newRecoverySecret, wrapRecovery, recoverRoot } from '../src/security/recovery.js';
import { sitePassword } from '../src/security/siteDerivation.js';
import { DEFAULT_POLICY } from '../src/security/passwordFormatter.js';
import { random, b64, wipe } from '../src/security/bytes.js';
import assert from 'node:assert/strict';
const source = path.resolve('../../version_1/backend/app/services/original_password_generator.py');
const baseline = spawnSync('python', ['-B', '-c', `import importlib.util,json,sys
spec=importlib.util.spec_from_file_location('baseline',sys.argv[1]); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
base=('alice','example.test','comparison-master','0123456789abcdef0123456789abcdef',20)
p=m.generate_password(*base)
out={}
for index,name,value in [(0,'username','other'),(1,'domain','different.example'),(2,'master_password','new-comparison-master')]:
 a=list(base);a[index]=value;out[name]=m.generate_password(*a)!=p
print(json.dumps(out))`, source], { encoding: 'utf8' });
if (baseline.status !== 0) throw Error('Read-only baseline comparison failed: check Python argon2-cffi availability');
const v1 = JSON.parse(baseline.stdout);
const root = newRoot(), device = random(32), salt = random(16);
const account = { account_id: b64(random(16)), revision: 0, derivation_version: 1, format_version: 1 };
const before = await sitePassword(root, account, DEFAULT_POLICY), f = await fingerprint(root);
const wrapped = await wrapRoot(root, 'new-comparison-master', salt, device, 'comparison', 'secure');
const opened = await unwrapRoot(wrapped, 'new-comparison-master', salt, device, 'comparison', 'secure');
assert.equal(await fingerprint(opened), f); assert.equal(await sitePassword(opened, account, DEFAULT_POLICY), before);
const secret = newRecoverySecret(), recovery = await wrapRecovery(root, secret, 'comparison');
const recovered = await recoverRoot(recovery, secret, 'comparison');
assert.equal(await sitePassword(recovered, account, DEFAULT_POLICY), before);
for (const [name, changed] of Object.entries(v1)) {
  assert.equal(changed, true);
  console.log(`${name}: actual Version 1 output CHANGED; Version 2 output UNCHANGED`);
}
console.log('Recovery: SAME root fingerprint and SAME site password');
console.log('Only booleans/statuses printed; no passwords, root, or recovery secret. Baseline imported with bytecode disabled.');
wipe(root, opened, recovered, device);
