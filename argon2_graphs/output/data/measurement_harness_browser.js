/* Executed inside a new headless Chrome profile. Actual modules are bundled by browser_driver.mjs. */
window.evalRun = async function(phase, cfg) {
  const C=window.evalApp.C, A=window.evalApp, rows=[], checks=[];
  const assert=(x,m)=>{if(!x)throw Error(m)};
  const test=(name,condition,note='')=>{checks.push({test:name,passed:!!condition,notes:note});assert(condition,name)};
  const timed=async(fn)=>{let start=performance.now();await fn();return performance.now()-start};
  const salt=new Uint8Array(Array.from({length:16},(_,i)=>i+1));
  const entry={id:'synthetic-site',userId:'unused',domain:cfg.site_domain,username:cfg.site_username,salt:C.b64(salt),length:cfg.comparison_password_length,upper:true,lower:true,digits:true,symbols:true,createdAt:0,updatedAt:0};
  const make=async(password)=>{await A.signup('synthetic-marker@example.invalid',password);const user=A.state().u;return {user,root:A.state().r,dk:await A.deviceKeys.get(user.id)}};
  const unlock=async(f,password)=>{const km=await C.passwordKey(password,C.unb64(f.user.authSalt));const kd=await C.deviceUnwrap(f.dk,f.user.deviceWrap);const ke=await C.derive(km,kd,`rootkey-pm/v1/${f.user.id}/primary`);return C.openSeal(ke,f.user.rootPrimary,C.aad(f.user.id,'primary-v1'))};
  if(phase==='argon2') {
    const configs=[...cfg.memory_mib.map(m=>({sweep:'memory',memory_mib:m,time_cost:3,parallelism:2})),...cfg.time_costs.map(t=>({sweep:'time',memory_mib:64,time_cost:t,parallelism:2})),...cfg.parallelism.map(p=>({sweep:'parallelism',memory_mib:64,time_cost:3,parallelism:p}))];
    for(const c of configs){const run=()=>argon2.hash({pass:cfg.master_password,salt,time:c.time_cost,mem:c.memory_mib*1024,parallelism:c.parallelism,hashLen:32,type:argon2.ArgonType.Argon2id});for(let i=0;i<cfg.warmups;i++)await run();for(let i=0;i<cfg.repetitions;i++)rows.push({...c,engine:'V2 browser WASM',run:i+1,latency_ms:await timed(run)});}
    const vector=await argon2.hash({pass:cfg.master_password,salt,time:3,mem:65536,parallelism:1,hashLen:32,type:argon2.ArgonType.Argon2id});
    return {rows,vector:{hash_hex:vector.hashHex,encoded:vector.encoded,salt_hex:Array.from(salt,b=>b.toString(16).padStart(2,'0')).join('')},userAgent:navigator.userAgent};
  }
  if(phase==='performance') {
    const f=await make(cfg.master_password);
    for(const operation of ['V2 unlock crypto','V2 post-unlock generation']){const run=operation==='V2 unlock crypto'?()=>unlock(f,cfg.master_password):()=>C.passwordFor(f.root,entry);for(let i=0;i<cfg.warmups;i++)await run();for(let i=0;i<cfg.repetitions;i++)rows.push({version:'V2',operation,run:i+1,latency_ms:await timed(run)});}
    const sessions=[];
    for(const count of cfg.session_counts){const run=async()=>{const root=await unlock(f,cfg.master_password);for(let j=0;j<count;j++)await C.passwordFor(root,{...entry,domain:`site${j}.example.com`})};for(let i=0;i<cfg.warmups;i++)await run();for(let i=0;i<cfg.repetitions;i++)sessions.push({version:'V2',password_count:count,run:i+1,latency_ms:await timed(run)});}
    return {rows,sessions};
  }
  if(phase==='guessing') {
    const f=await make(cfg.attack_master_password);const known=await C.passwordFor(f.root,entry);
    let wrong=false;try{await C.deviceUnwrap(undefined,f.user.deviceWrap)}catch{wrong=true}
    test('Model A: no CryptoKey cannot unwrap kd',wrong,'No numeric throughput is assigned to an unavailable MP-verification route.');
    let start=performance.now(),found=false;
    for(let i=1;i<=cfg.candidate_count;i++){const candidate=`BenchmarkPass${String(i).padStart(4,'0')}!`,t=performance.now();let match=false;try{const root=await unlock(f,candidate);match=await C.passwordFor(root,entry)===known}catch{};const elapsed=(performance.now()-start)/1000;rows.push({scenario:'V2 records + usable device CryptoKey',candidate:i,latency_ms:performance.now()-t,elapsed_seconds:elapsed,match,cumulative_guesses:i,guesses_per_second:i/elapsed});if(match){found=true;break}if(elapsed>cfg.attack_deadline_seconds_per_scenario)throw Error('Bounded attack deadline exceeded')}
    test('Model B recovered synthetic MP at configured position',found&&rows.at(-1).candidate===cfg.correct_candidate_position);
    const kr=await C.derive(C.recoveryBytes(A.state().recovery),C.unb64(f.user.rootRecovery.salt),`rootkey-pm/v1/${f.user.id}/recovery`);
    const root=await C.openSeal(kr,f.user.rootRecovery,C.aad(f.user.id,'recovery-v1'));
    test('Recovery ciphertext + recovery code decrypts root without MP/device/TOTP',await C.passwordFor(root,entry)===known);
    return {rows,checks,model_A:'Direct MP verification path unavailable for logical user/entry ciphertext records without usable device CryptoKey or recovery code. Backend SQLite alone contains no root wrappers.'};
  }
  if(phase==='storage') {
    const mp='SYNTHETIC_MP_MARKER_85e8!', f=await make(mp), code=A.state().recovery;
    const persisted={...entry,userId:f.user.id};await A.entries.put(persisted);
    const website=await C.passwordFor(f.root,persisted);
    const user=await A.users.get(f.user.id),key=await A.deviceKeys.get(f.user.id),all=await A.entries.all(f.user.id);
    const stores={users:[user],entries:all,deviceKey:{type:key.type,algorithm:key.algorithm,extractable:key.extractable,usages:key.usages}};
    const text=JSON.stringify(stores);
    const markers={master_password:mp,website_password:website,root_base64:C.b64(f.root),root_hex:Array.from(f.root,b=>b.toString(16).padStart(2,'0')).join(''),recovery_code:code,recovery_compact:code.replaceAll('-',''),email:user.email,domain:entry.domain,username:entry.username};
    const marker_scan=Object.entries(markers).map(([marker,value])=>({marker,plaintext_found:text.includes(value)}));
    for(const m of marker_scan)test(`Logical IndexedDB marker ${m.marker}`,['email','domain','username'].includes(m.marker)?m.plaintext_found:!m.plaintext_found);
    let exportRejected=false;try{await crypto.subtle.exportKey('raw',key)}catch{exportRejected=true}test('Device key export rejected',exportRejected);
    test('Persisted non-extractable CryptoKey can unwrap kd', (await C.deviceUnwrap(key,user.deviceWrap)).length===32,'Non-extractability does not prevent same-origin use.');
    await A.signin(user,mp);test('Actual signin restores root',C.b64(A.state().r)===C.b64(f.root));
    const before=C.b64(A.state().r);await A.reset(user,code,'SYNTHETIC_NEW_MP_827!');const afterUser=A.state().u;
    test('Actual recovery/reset retains root',C.b64(A.state().r)===before);
    test('Actual reset retains recovery wrapper',JSON.stringify(afterUser.rootRecovery)===JSON.stringify(user.rootRecovery));
    test('Actual reset changes primary ciphertext and device wrapper',afterUser.rootPrimary.data!==user.rootPrimary.data&&afterUser.deviceWrap.data!==user.deviceWrap.data);
    let oldRejected=false;try{await A.signin(afterUser,mp)}catch{oldRejected=true}test('Old MP fails after reset',oldRejected);
    await A.signin(afterUser,'SYNTHETIC_NEW_MP_827!');test('New MP works after reset',C.b64(A.state().r)===before);
    test('Site password unchanged after MP reset',await C.passwordFor(A.state().r,persisted)===website);
    A.setEdit(persisted);await A.save({...persisted});const saved=(await A.entries.all(user.id))[0];
    test('Actual save unchanged identity preserves salt and password',saved.salt===persisted.salt&&await C.passwordFor(f.root,saved)===website,'Observed limitation: no password rotation for unchanged settings.');
    test('Domain participates in derivation',await C.passwordFor(f.root,{...entry,domain:'other.example.com'})!==website);
    test('Username participates in derivation',await C.passwordFor(f.root,{...entry,username:'other_user'})!==website);
    test('Equivalent normalized domains reproduce',await C.passwordFor(f.root,{...entry,domain:'HTTPS://WWW.EXAMPLE.COM/path'})===website);
    test('Length change preserves prefix',await C.passwordFor(f.root,{...entry,length:12})===website.slice(0,12));
    test('Untrimmed username preview differs from saved username',await C.passwordFor(f.root,{...entry,username:' benchmark_user '})!==website);
    const fresh=C.b64(C.bytes(16));const rename={...saved,domain:'renamed.example.com',salt:fresh};const preview=await C.passwordFor(f.root,rename);A.setEdit(saved);await A.save(rename);const renamed=(await A.entries.all(user.id))[0];
    test('Actual rename save preserves prior salt despite new preview salt',renamed.salt===saved.salt&&await C.passwordFor(f.root,renamed)!==preview,'Observed preview/save mismatch, not a security improvement.');
    const recKey=await C.derive(C.recoveryBytes(code),C.unb64(user.rootRecovery.salt),`rootkey-pm/v1/${user.id}/recovery`);
    test('Recovery cryptography works without TOTP',C.b64(await C.openSeal(recKey,user.rootRecovery,C.aad(user.id,'recovery-v1')))===before);
    let tamper=false;try{const b=C.unb64(afterUser.rootPrimary.data);b[0]^=1;await C.openSeal(await C.derive(await C.passwordKey('SYNTHETIC_NEW_MP_827!',C.unb64(afterUser.authSalt)),await C.deviceUnwrap(await A.deviceKeys.get(user.id),afterUser.deviceWrap),`rootkey-pm/v1/${user.id}/primary`),{...afterUser.rootPrimary,data:C.b64(b)},C.aad(user.id,'primary-v1'))}catch{tamper=true}test('Root ciphertext tampering rejected',tamper);
    test('No app local/sessionStorage writes',localStorage.length===0&&sessionStorage.length===0);
    return {checks,marker_scan,stores,scope:'Actual IndexedDB stores in isolated Chrome origin; logical records scanned, not browser forensic residue. Recovery download is intentionally plaintext if user downloads it.'};
  }
  throw Error('Unknown phase '+phase);
};
