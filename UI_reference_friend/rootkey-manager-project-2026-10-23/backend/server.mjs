import express from 'express';
import { DatabaseSync } from 'node:sqlite';
import * as OTPAuth from 'otpauth';
import { randomBytes, createCipheriv, createDecipheriv } from 'node:crypto';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const here=dirname(fileURLToPath(import.meta.url));
const dataDir=join(here,'..','.local');
await mkdir(dataDir,{recursive:true});
const keyPath=join(dataDir,'otp-encryption.key');
let serverKey;
try{serverKey=await readFile(keyPath)}catch{serverKey=randomBytes(32);await writeFile(keyPath,serverKey,{mode:0o600,flag:'wx'}).catch(async e=>{if(e.code!=='EEXIST')throw e;serverKey=await readFile(keyPath)})}
if(serverKey.length!==32)throw new Error('Invalid local OTP encryption key');
const db=new DatabaseSync(join(dataDir,'auth.sqlite'));
db.exec(`PRAGMA journal_mode=WAL;
CREATE TABLE IF NOT EXISTS accounts(id TEXT PRIMARY KEY,email TEXT NOT NULL UNIQUE,created_at INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS otp_secrets(user_id TEXT PRIMARY KEY REFERENCES accounts(id) ON DELETE CASCADE,secret_iv TEXT NOT NULL,secret_cipher TEXT NOT NULL,pending INTEGER NOT NULL DEFAULT 1,updated_at INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS otp_attempts(user_id TEXT PRIMARY KEY,window_start INTEGER NOT NULL,failures INTEGER NOT NULL DEFAULT 0,locked_until INTEGER NOT NULL DEFAULT 0);`);
const app=express();app.disable('x-powered-by');app.use(express.json({limit:'8kb'}));
const encrypt=(plain)=>{const iv=randomBytes(12),c=createCipheriv('aes-256-gcm',serverKey,iv);const body=Buffer.concat([c.update(plain,'utf8'),c.final()]);return {iv:iv.toString('base64'),cipher:Buffer.concat([body,c.getAuthTag()]).toString('base64')}};
const decrypt=(iv,cipher)=>{const b=Buffer.from(cipher,'base64'),d=createDecipheriv('aes-256-gcm',serverKey,Buffer.from(iv,'base64'));d.setAuthTag(b.subarray(-16));return Buffer.concat([d.update(b.subarray(0,-16)),d.final()]).toString('utf8')};
const account=(id)=>db.prepare('SELECT id,email FROM accounts WHERE id=?').get(id);
function validTotp(secret,token){if(typeof token!=='string'||!/^\d{6}$/.test(token))return false;const totp=new OTPAuth.TOTP({secret:OTPAuth.Secret.fromBase32(secret),digits:6,period:30,algorithm:'SHA1'});return totp.validate({token,window:1})!==null}
function rateLimit(req,res,next){const id=req.body?.userId;if(!id)return res.status(400).json({error:'Invalid request'});const now=Date.now(),row=db.prepare('SELECT * FROM otp_attempts WHERE user_id=?').get(id);if(row?.locked_until>now)return res.status(429).json({error:'Too many attempts. Try again later.'});req.otpUserId=id;req.otpAttemptFailed=()=>{const start=row&&now-row.window_start<60000?row.window_start:now,failures=(row&&start===row.window_start?row.failures:0)+1,locked=failures>=5?now+5*60_000:0;db.prepare('INSERT INTO otp_attempts(user_id,window_start,failures,locked_until) VALUES(?,?,?,?) ON CONFLICT(user_id) DO UPDATE SET window_start=excluded.window_start,failures=excluded.failures,locked_until=excluded.locked_until').run(id,start,failures,locked)};req.otpAttemptSucceeded=()=>db.prepare('DELETE FROM otp_attempts WHERE user_id=?').run(id);next()}
app.get('/api/health',(_req,res)=>res.json({ok:true}));
app.post('/api/accounts/register',(req,res)=>{const{id,email}=req.body??{};if(typeof id!=='string'||id.length<8||id.length>64||typeof email!=='string'||email.length>254||!/^\S+@\S+\.\S+$/.test(email))return res.status(400).json({error:'Invalid account details'});try{db.prepare('INSERT INTO accounts(id,email,created_at) VALUES(?,?,?)').run(id,email.toLowerCase(),Date.now());res.status(201).json({ok:true})}catch{res.status(409).json({error:'Account already registered'})}});
app.get('/api/otp/status/:id',(req,res)=>{if(!account(req.params.id))return res.status(404).json({error:'Account not found'});const row=db.prepare('SELECT pending FROM otp_secrets WHERE user_id=?').get(req.params.id);res.json({enabled:!!row&&!row.pending})});
app.post('/api/otp/enroll',(req,res)=>{const {userId}=req.body??{},a=account(userId);if(!a)return res.status(404).json({error:'Account not found'});const existing=db.prepare('SELECT pending FROM otp_secrets WHERE user_id=?').get(userId);if(existing&&!existing.pending)return res.status(409).json({error:'Two-factor authentication is already enabled'});const secret=new OTPAuth.Secret({size:20}).base32;const encrypted=encrypt(secret);db.prepare('INSERT INTO otp_secrets(user_id,secret_iv,secret_cipher,pending,updated_at) VALUES(?,?,?,1,?) ON CONFLICT(user_id) DO UPDATE SET secret_iv=excluded.secret_iv,secret_cipher=excluded.secret_cipher,pending=1,updated_at=excluded.updated_at').run(userId,encrypted.iv,encrypted.cipher,Date.now());const totp=new OTPAuth.TOTP({issuer:'Rootkey',label:a.email,algorithm:'SHA1',digits:6,period:30,secret:OTPAuth.Secret.fromBase32(secret)});res.json({secret,otpauth:totp.toString()})});
app.post('/api/otp/confirm',rateLimit,(req,res)=>{const row=db.prepare('SELECT * FROM otp_secrets WHERE user_id=? AND pending=1').get(req.otpUserId);if(!row)return res.status(404).json({error:'No pending enrollment'});if(!validTotp(decrypt(row.secret_iv,row.secret_cipher),req.body.token)){req.otpAttemptFailed();return res.status(401).json({error:'Invalid authenticator code'});}req.otpAttemptSucceeded();db.prepare('UPDATE otp_secrets SET pending=0,updated_at=? WHERE user_id=?').run(Date.now(),req.otpUserId);res.json({enabled:true})});
app.post('/api/otp/verify',rateLimit,(req,res)=>{const row=db.prepare('SELECT * FROM otp_secrets WHERE user_id=? AND pending=0').get(req.otpUserId);if(!row)return res.status(403).json({error:'Authenticator verification required'});if(!validTotp(decrypt(row.secret_iv,row.secret_cipher),req.body.token)){req.otpAttemptFailed();return res.status(401).json({error:'Invalid authenticator code'});}req.otpAttemptSucceeded();res.json({verified:true})});
app.post('/api/otp/disable',rateLimit,(req,res)=>{const row=db.prepare('SELECT * FROM otp_secrets WHERE user_id=? AND pending=0').get(req.otpUserId);if(!row)return res.status(404).json({error:'Two-factor authentication is not enabled'});if(!validTotp(decrypt(row.secret_iv,row.secret_cipher),req.body.token)){req.otpAttemptFailed();return res.status(401).json({error:'Invalid authenticator code'});}req.otpAttemptSucceeded();db.prepare('DELETE FROM otp_secrets WHERE user_id=?').run(req.otpUserId);res.json({enabled:false})});
const port=Number(process.env.API_PORT||4174);app.listen(port,'127.0.0.1',()=>console.log(`Local auth API listening on http://127.0.0.1:${port}`));

