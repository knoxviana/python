const { chromium } = require('playwright');
const path = require('path'); const fs = require('fs');
const FONTS = `<link href="https://fonts.googleapis.com/css2?family=Inter+Tight:wght@700;800&family=IBM+Plex+Mono:wght@600&family=Bebas+Neue&display=swap" rel="stylesheet">`;
const img = (f) => 'data:image/jpeg;base64,' + fs.readFileSync(f).toString('base64');
const capa='x.jpg';
const capaSrc = img(path.join(__dirname,'fotos','corredor.jpg'));
const html = `<!DOCTYPE html><html><head>${FONTS}<style>*{margin:0;padding:0;box-sizing:border-box}
body{width:1080px;height:1920px;overflow:hidden;font-family:'Inter Tight',sans-serif;background:#F6EFE5;color:#21160F;position:relative}
.pontos{position:absolute;inset:0;background-image:radial-gradient(#21160F22 2px,transparent 2px);background-size:28px 28px}
.mono{font-family:'IBM Plex Mono',monospace;font-weight:600;letter-spacing:.16em;text-transform:uppercase}
.bebas{font-family:'Bebas Neue';line-height:.9}
</style></head><body><div class="pontos"></div>
<div class="mono" style="position:absolute;top:120px;left:72px;right:72px;display:flex;justify-content:space-between;font-size:26px"><span>Novo post no feed</span><span>→</span></div>
<div style="position:absolute;top:220px;left:72px;font-size:120px;font-weight:800;letter-spacing:-.04em;line-height:.95">Seu nome<br/>na porta,<br/>no Pagani.</div>
<div style="position:absolute;top:640px;left:50%;transform:translateX(-50%) rotate(-3deg);width:700px;background:#fff;border:3px solid #21160F;box-shadow:16px 16px 0 #21160F;padding:18px">
 <img src="${capaSrc}" style="width:100%;height:660px;object-fit:cover;display:block"/><div class="mono" style="font-size:22px;padding-top:16px;display:flex;justify-content:space-between"><span>Fórum e Prefeitura a pé</span><span>Pagani</span></div></div>
<div class="mono" style="position:absolute;top:610px;right:120px;transform:rotate(8deg);background:#A9622F;color:#F6EFE5;padding:16px 26px;font-size:26px;border:3px solid #21160F">📍 Palhoça</div>
<div style="position:absolute;left:72px;right:72px;bottom:170px">
 <div class="mono" style="font-size:26px;margin-bottom:24px">Valores e disponibilidade</div>
 <div style="background:#21160F;color:#F6EFE5;border-radius:999px;padding:34px 40px;font-size:54px;font-weight:800;letter-spacing:-.02em;display:flex;justify-content:space-between;align-items:center"><span>WhatsApp (48) 99979-2635</span><span>→</span></div>
 <div class="mono" style="font-size:22px;margin-top:26px;opacity:.7">Sala para alugar · Pagani · Palhoça SC</div>
</div></body></html>`;
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1080,height:1920}});
await p.setContent(html,{waitUntil:'networkidle'});await p.evaluate(()=>document.fonts.ready);
fs.mkdirSync(path.join(__dirname,'stories'),{recursive:true});
await p.screenshot({path:path.join(__dirname,'stories','story_loc_1712.jpg'),type:'jpeg',quality:90});await b.close();})();
