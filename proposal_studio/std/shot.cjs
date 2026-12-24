// 쪽 맞춤 보고 + PDF. node shot.cjs <html> <pdf>
const {chromium}=require('playwright');(async()=>{const [,,h,pdf]=process.argv;const b=await chromium.launch(),p=await b.newPage({viewport:{width:794,height:1123}});await p.goto('file://'+h,{waitUntil:'networkidle'});await p.waitForSelector('body[data-ready="1"]',{state:'attached',timeout:90000});
const tz=await p.evaluate(()=>window.__TOC);if(tz===0)console.log('목차 넘침: toc_fs 를 낮추거나 목차를 짧게');
const R=await p.evaluate(()=>window.__R);const bad=R.map(r=>[r[0],[r[1]<.62&&'너무 빽빽함(나누기)',r[1]>2.2&&'내용 부족',r[2]>40&&'빈 자리 '+r[2],r[2]<0&&'넘침 '+-r[2],r[3]>12&&'가로 넘침 '+r[3]].filter(Boolean)]).filter(x=>x[1].length);
console.log(`본문 ${R.length}쪽, 손볼 쪽 ${bad.length}`);bad.forEach(x=>console.log(x[0],x[1].join(', ')));await p.pdf({path:pdf,preferCSSPageSize:true,printBackground:true});await b.close()})().catch(e=>{console.error(e);process.exit(1)})
