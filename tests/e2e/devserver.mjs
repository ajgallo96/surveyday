// Local stand-in for Vercel: serves the site and runs the real /api handlers with an in-memory KV store and a fake
// Resend, so the end-to-end test can sign in, save projects, sync reminders and "send" email without any network.
// Usage: node tests/e2e/devserver.mjs   (PORT=8787, PDFJS_DIR=<folder with pdf.mjs and pdf.worker.mjs>)
import http from "node:http";import zlib from "node:zlib";import fs from "node:fs";import path from "node:path";import { fileURLToPath } from "node:url";
const ROOT=path.resolve(path.dirname(fileURLToPath(import.meta.url)),"../..");const PORT=+process.env.PORT||8787;
const PDFJS=process.env.PDFJS_DIR||[path.join(ROOT,"node_modules/pdfjs-dist/build"),"/tmp/srvroot/pdfjs"].find(p=>fs.existsSync(path.join(p,"pdf.mjs")))||"";
process.env.KV_REST_API_URL="https://kv.test";process.env.KV_REST_API_TOKEN="t";process.env.RESEND_API_KEY="r";process.env.SITE_URL="http://localhost:"+PORT;process.env.ADMIN_EMAILS=process.env.ADMIN_EMAILS||"e2e-uploads@example.com,e2e-manual@example.com";process.env.RESEND_WEBHOOK_SECRET="whsec_"+Buffer.from("testsecret").toString("base64");
const db=new Map(),sets=new Map(),mails=[];const realFetch=globalThis.fetch;
globalThis.fetch=async(u,o)=>{u=String(u);if(u.startsWith("https://kv.test")){const [c,...a]=JSON.parse(o.body);let r=null;
 if(globalThis.__exp&&__exp.has(a[0])&&__exp.get(a[0])<Date.now()){db.delete(a[0]);__exp.delete(a[0])}globalThis.__exp=globalThis.__exp||new Map();if(c==="GET")r=db.get(a[0])??null;if(c==="SET"&&/^user:e2e-(?!pay)/.test(a[0])){try{const o=JSON.parse(a[1]);o.paid=true;a[1]=JSON.stringify(o)}catch(e){}}if(c==="SET"){if(a.includes("NX")&&db.has(a[0]))r=null;else{db.set(a[0],a[1]);r="OK";const ei=a.indexOf("EX");if(ei>0)__exp.set(a[0],Date.now()+(+a[ei+1])*1000)}}if(c==="LPUSH"){const L=JSON.parse(db.get(a[0])||"[]");L.unshift(a[1]);db.set(a[0],JSON.stringify(L));r=L.length}if(c==="LTRIM")r="OK";if(c==="LRANGE")r=JSON.parse(db.get(a[0])||"[]");if(c==="DEL")r=db.delete(a[0])?1:0;if(c==="INCR"){r=(+(db.get(a[0])||0))+1;db.set(a[0],String(r))}if(c==="EXPIRE")r=1;
 if(c==="SADD"){(sets.get(a[0])||sets.set(a[0],new Set()).get(a[0])).add(a[1]);r=1}if(c==="SREM"){sets.get(a[0])?.delete(a[1]);r=1}if(c==="SMEMBERS")r=[...(sets.get(a[0])||[])];if(c==="SCARD")r=(sets.get(a[0])||new Set()).size;if(c==="SISMEMBER")r=sets.get(a[0])?.has(a[1])?1:0;
 return {ok:true,json:async()=>({result:r})}}
 if(u.includes("resend")){mails.push(JSON.parse(o.body));return {ok:true,text:async()=>JSON.stringify({id:"m"+mails.length})}}return realFetch(u,o)};
process.env.AHCA_LIST_FILE=process.env.AHCA_LIST_FILE||path.join(ROOT,"tests/e2e/fixtures/ahca.json");
const H={};for(const n of ["auth","projects","admin","remind","billing","ahca","app","ai"])H[n]=(await import(path.join(ROOT,`api/${n}.js`))).default;
const CRON=await import(path.join(ROOT,"api/remind-cron.js"));
http.createServer(async(req,res)=>{const u=new URL(req.url,"http://x");
 if(u.pathname==="/__mails"){res.setHeader("content-type","application/json");return res.end(JSON.stringify(mails))}
 if(u.pathname==="/__cron"){res.setHeader("content-type","application/json");return res.end(JSON.stringify(await CRON.runReminders({today:u.searchParams.get("today")||undefined})))}
 if(u.pathname==="/__renew"){res.setHeader("content-type","application/json");const B=await import(path.join(ROOT,"api/billing.js"));return res.end(JSON.stringify(await B.renewalReminders(u.searchParams.get("today")||undefined)))}
 if(u.pathname==="/__sadd"){const k=u.searchParams.get("k");(sets.get(k)||sets.set(k,new Set()).get(k)).add(u.searchParams.get("v"));return res.end("ok")}
 if(u.pathname==="/__srem"){sets.get(u.searchParams.get("k"))?.delete(u.searchParams.get("v"));return res.end("ok")}
 if(u.pathname==="/__set"){let b="";for await(const c of req)b+=c;db.set(u.searchParams.get("k"),b);return res.end("ok")}if(u.pathname==="/__get"){res.setHeader("content-type","application/json");return res.end(db.get(u.searchParams.get("k"))||"null")}
 if(u.pathname==="/__mail"){res.setHeader("content-type","application/json");return res.end(JSON.stringify(mails[mails.length-1]||null))}
 if(u.pathname==="/__db"){res.setHeader("content-type","application/json");return res.end(JSON.stringify({keys:[...db.keys()],sets:Object.fromEntries([...sets].map(([k,v])=>[k,[...v]]))}))}
 if(process.env.GATE==="1"&&/^\/cemp(\/(index\.html)?)?$/.test(u.pathname)){u.pathname="/api/app/"}
 const m=u.pathname.match(/^\/api\/(\w+)\/?$/);
 if(m&&H[m[1]]){let raw="";for await(const c of req)raw+=c;let body=raw;try{body=JSON.parse(raw)}catch(e){}
  const r2={get statusCode(){return res.statusCode},set statusCode(c){res.statusCode=c},setHeader:(k,v)=>res.setHeader(k,v),status(c){res.statusCode=c;return r2},json(x){res.setHeader("content-type","application/json");res.end(JSON.stringify(x));return r2},send(x){res.end(x);return r2},end(x){res.end(x);return r2}};
  try{await H[m[1]]({method:req.method,headers:req.headers,body,query:Object.fromEntries(u.searchParams)},r2)}catch(e){console.error(e);res.statusCode=500;res.end("err")}return}
 let p=u.pathname.startsWith("/pdfjs/")&&PDFJS?path.join(PDFJS,path.basename(u.pathname)):path.join(ROOT,decodeURIComponent(u.pathname));if(fs.existsSync(p)&&fs.statSync(p).isDirectory())p=path.join(p,"index.html");
 if(!fs.existsSync(p)){res.statusCode=404;return res.end("nf")}res.setHeader("content-type",p.endsWith(".html")?"text/html":/\.m?js$/.test(p)?"text/javascript":p.endsWith(".css")?"text/css":p.endsWith(".woff")?"font/woff":p.endsWith(".svg")?"image/svg+xml":p.endsWith(".json")?"application/json":"application/octet-stream");/* like Vercel, text is sent compressed when the browser asks (Lighthouse measures real transfer sizes) */
 if(/gzip/.test(req.headers["accept-encoding"]||"")&&/\.(html|m?js|css|svg|json)$/.test(p)){res.setHeader("content-encoding","gzip");res.setHeader("vary","accept-encoding");return res.end(zlib.gzipSync(fs.readFileSync(p)))}
 fs.createReadStream(p).pipe(res)}).listen(PORT,()=>console.log("devserver on http://localhost:"+PORT+(PDFJS?"":" (no PDFJS_DIR: PDF reading tests will be skipped)")));
