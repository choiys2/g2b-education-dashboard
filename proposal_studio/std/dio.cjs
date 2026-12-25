// draw.io 편집기를 화면 없이 열어 mxGraph XML 여러 개를 SVG 로 바꾼다. node dio.cjs <drawio 폴더> <폴더: *.drawio → *.svg>
// 네트워크: 127.0.0.1 만 연다. 바깥 요청은 막는다.
const http=require('http'),fs=require('fs'),path=require('path');
let pw;try{pw=require('playwright')}catch(e){pw=require('/opt/node22/lib/node_modules/playwright')}
const [root,dir]=process.argv.slice(2),M={'.html':'text/html','.js':'text/javascript','.css':'text/css','.svg':'image/svg+xml','.png':'image/png','.xml':'text/xml','.txt':'text/plain','.gif':'image/gif'};
const HOST='<!doctype html><body style="margin:0"><iframe id=f style="width:1200px;height:800px;border:0" src="/index.html?embed=1&proto=json&spin=0&libraries=0&noSaveBtn=1&noExitBtn=1&dark=0&lang=en&stealth=1&offline=1"></iframe><script>window.Q=[];window.W=[];addEventListener("message",e=>{try{const m=JSON.parse(e.data);const w=W.findIndex(x=>x.ev===m.event);if(w>=0)W.splice(w,1)[0].ok(m);else Q.push(m)}catch(x){}});window.wait=ev=>new Promise(ok=>{const i=Q.findIndex(m=>m.event===ev);if(i>=0)return ok(Q.splice(i,1)[0]);W.push({ev,ok})});window.send=o=>document.getElementById("f").contentWindow.postMessage(JSON.stringify(o),"*")</script>';
const sv=http.createServer((q,r)=>{const u=decodeURIComponent(q.url.split('?')[0]);if(u==='/__host'){r.setHeader('content-type','text/html');return r.end(HOST)}
  const p=path.join(root,path.normalize(u));if(!p.startsWith(path.resolve(root))||!fs.existsSync(p)||fs.statSync(p).isDirectory()){r.statusCode=404;return r.end()}
  r.setHeader('content-type',M[path.extname(p)]||'application/octet-stream');fs.createReadStream(p).pipe(r)});
sv.listen(0,'127.0.0.1',async()=>{const b=await pw.chromium.launch(),o='http://127.0.0.1:'+sv.address().port;let code=0;
  try{const pg=await b.newPage();await pg.route('**/*',t=>t.request().url().startsWith(o)||/^(data|blob):/.test(t.request().url())?t.continue():t.abort());
    await pg.goto(o+'/__host');await pg.evaluate(()=>Promise.race([wait('init'),new Promise((_,n)=>setTimeout(()=>n(new Error('draw.io 가 열리지 않음')),40000))]));
    for(const f of fs.readdirSync(dir).filter(x=>x.endsWith('.drawio')&&!fs.existsSync(path.join(dir,x.replace('.drawio','.svg'))))){
      const xml=fs.readFileSync(path.join(dir,f),'utf8');
      const d=await pg.evaluate(async x=>{Q.length=0;send({action:'load',xml:x,autosave:0});await wait('load');send({action:'export',format:'svg',border:0,background:'none',theme:'light',keepTheme:true,embedImages:false});return (await Promise.race([wait('export'),new Promise((_,n)=>setTimeout(()=>n(new Error('시간 초과')),15000))])).data},xml);
      fs.writeFileSync(path.join(dir,f.replace('.drawio','.svg')),Buffer.from(d.split(',')[1],'base64'))}
  }catch(e){console.error(String(e.message||e));code=1}
  await b.close();sv.close();process.exit(code)});
