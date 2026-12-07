const argon2: any = (window as any).argon2;
import { hkdf } from '@noble/hashes/hkdf';
import { sha256 } from '@noble/hashes/sha256';
import { hmac } from '@noble/hashes/hmac';
import { base32nopad as base32 } from '@scure/base';

const te = new TextEncoder();
const bytes = (n:number) => crypto.getRandomValues(new Uint8Array(n));
const cat = (...a:Uint8Array[]) => { const out=new Uint8Array(a.reduce((s,x)=>s+x.length,0)); let p=0; for(const x of a){out.set(x,p);p+=x.length} return out };
const u32=(n:number)=>new Uint8Array([n>>>24,n>>>16&255,n>>>8&255,n&255]);
const b64=(x:Uint8Array)=>btoa(String.fromCharCode(...x));
const unb64=(s:string)=>Uint8Array.from(atob(s),c=>c.charCodeAt(0));
const canon=(o:unknown)=>te.encode(JSON.stringify(o));
async function passwordKey(p:string,s:Uint8Array){if(!argon2?.hash)throw new Error("Argon2 WebAssembly could not load. Refresh the app and try again.");const r=await argon2.hash({pass:p,salt:s,time:3,mem:65536,hashLen:32,parallelism:1,type:argon2.ArgonType.Argon2id});return Uint8Array.from(r.hash)}
async function derive(k:Uint8Array,s:Uint8Array,info:string){return hkdf(sha256,k,s,te.encode(info),32)}
async function seal(key:Uint8Array,plain:Uint8Array,aad:Uint8Array){const iv=bytes(12), ck=await crypto.subtle.importKey('raw',key,'AES-GCM',false,['encrypt']);const c=new Uint8Array(await crypto.subtle.encrypt({name:'AES-GCM',iv,additionalData:aad,tagLength:128},ck,plain));return {iv:b64(iv),data:b64(c)}}
async function openSeal(key:Uint8Array,record:{iv:string,data:string},aad:Uint8Array){const ck=await crypto.subtle.importKey('raw',key,'AES-GCM',false,['decrypt']);return new Uint8Array(await crypto.subtle.decrypt({name:'AES-GCM',iv:unb64(record.iv),additionalData:aad,tagLength:128},ck,unb64(record.data)))}
function aad(userId:string,purpose:string){return canon({v:1,userId,purpose})}
function recoveryCode(){const c=base32.encode(bytes(32)).replace(/=/g,'');return c.match(/.{1,4}/g)!.join('-')}
function recoveryBytes(s:string){return base32.decode(s.replace(/-/g,'').toUpperCase())}
function normDomain(d:string){let x=d.trim().toLowerCase();if(!/^https?:\/\//.test(x))x='https://'+x;const u=new URL(x);return u.hostname.replace(/^www\./,'')}
function pack(parts:string[]){return cat(...parts.flatMap(s=>[u32(te.encode(s).length),te.encode(s)]))}
async function passwordFor(root:Uint8Array,entry:{domain:string;username:string;salt:string;length:number;upper:boolean;lower:boolean;digits:boolean;symbols:boolean}){const site=normDomain(entry.domain), key=hkdf(sha256,root,unb64(entry.salt),pack(['rootkey-pm/site/v1',site,entry.username]),32);const digest=hmac(sha256,key,pack(['rootkey-pm/password/v1',site,entry.username,entry.salt]));let alphabet='';if(entry.lower)alphabet+='abcdefghijkmnopqrstuvwxyz';if(entry.upper)alphabet+='ABCDEFGHJKLMNPQRSTUVWXYZ';if(entry.digits)alphabet+='23456789';if(entry.symbols)alphabet+='!@#$%^&*()-_=+';if(!alphabet)throw new Error('Select at least one character set');let out='',counter=0;for(let round=0;out.length<entry.length;round++){const block=round===0?digest:hmac(sha256,key,cat(digest,u32(++counter)));for(let i=0;i<block.length&&out.length<entry.length;i++){const lim=256-(256%alphabet.length);if(block[i]<lim)out+=alphabet[block[i]%alphabet.length]}}return out}
function deviceKey():Promise<CryptoKey>{return crypto.subtle.generateKey({name:'AES-GCM',length:256},false,['encrypt','decrypt'])}
async function deviceWrap(k:CryptoKey,raw:Uint8Array){const iv=bytes(12),c=new Uint8Array(await crypto.subtle.encrypt({name:'AES-GCM',iv,additionalData:te.encode('rootkey-pm/device/v1')},k,raw));return {iv:b64(iv),data:b64(c)}}
async function deviceUnwrap(k:CryptoKey,w:{iv:string,data:string}){return new Uint8Array(await crypto.subtle.decrypt({name:'AES-GCM',iv:unb64(w.iv),additionalData:te.encode('rootkey-pm/device/v1')},k,unb64(w.data)))}
export const cryptoOps={bytes,b64,unb64,passwordKey,derive,seal,openSeal,aad,recoveryCode,recoveryBytes,passwordFor,deviceKey,deviceWrap,deviceUnwrap};
export type { };




