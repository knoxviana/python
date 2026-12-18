const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const img = 'data:image/jpeg;base64,' + fs.readFileSync(path.join(__dirname,'fotos','ano_estrelinhas.jpg')).toString('base64');
const html = `<!DOCTYPE html><html><head><link href="https://fonts.googleapis.com/css2?family=Inter+Tight:wght@700;800&family=IBM+Plex+Mono:wght@600&family=Bebas+Neue&display=swap" rel="stylesheet"><style>
*{margin:0;padding:0;box-sizing:border-box}body{width:1080px;height:1920px;overflow:hidden;font-family:'Inter Tight';color:#F6EFE5;position:relative;background:#21160F}
.mono{font-family:'IBM Plex Mono';font-weight:600;letter-spacing:.16em;text-transform:uppercase}</style></head><body>
<img src="${img}" style="position:absolute;inset:0;width:100%;height:100%;object-fit:cover"/>
<div style="position:absolute;inset:0;background:linear-gradient(180deg,#21160Fcc 0%,#21160F33 30%,#21160F44 55%,#21160Fee 80%)"></div>
<div class="mono" style="position:absolute;top:120px;left:72px;right:72px;display:flex;justify-content:space-between;font-size:26px;color:#E7C27D"><span>31 · 12</span><span>Espaço Pagani</span></div>
<div style="position:absolute;top:220px;left:72px;right:72px">
 <div style="font-family:'Bebas Neue';font-size:240px;line-height:.9;color:#E7C27D">Feliz<br>2027!</div>
 <div style="font-size:62px;font-weight:800;letter-spacing:-.03em;line-height:1.08;margin-top:30px;max-width:900px">Que este seja o ano do seu nome na porta.</div></div>
<div style="position:absolute;left:72px;right:72px;bottom:190px">
 <div class="mono" style="font-size:26px;margin-bottom:24px">Valores e disponibilidade</div>
 <div style="border-radius:999px;padding:34px 40px;font-size:54px;font-weight:800;display:flex;justify-content:space-between;background:#E7C27D;color:#21160F"><span>WhatsApp (48) 99979-2635</span><span>→</span></div>
 <div class="mono" style="font-size:22px;margin-top:26px;opacity:.8">Sala para alugar · Pagani · Palhoça SC</div></div>
</body></html>`;
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1080,height:1920}});
await p.setContent(html,{waitUntil:'networkidle'});await p.screenshot({path:path.join(__dirname,'agenda/3112/story2.jpg'),type:'jpeg',quality:90});await b.close();})();
