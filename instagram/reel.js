const { chromium } = require('playwright');
const path = require('path'); const fs = require('fs');
const FONTS = `<link href="https://fonts.googleapis.com/css2?family=Inter+Tight:wght@600;700;800&family=IBM+Plex+Mono:wght@600&family=Bebas+Neue&display=swap" rel="stylesheet">`;
const foto = n => 'data:image/jpeg;base64,' + fs.readFileSync(path.join(__dirname,'fotos',n+'.jpg')).toString('base64');
const cena = (f, topo, titulo, sub) => `<!DOCTYPE html><html><head>${FONTS}<style>*{margin:0;padding:0;box-sizing:border-box}
body{width:1080px;height:1920px;overflow:hidden;font-family:'Inter Tight',sans-serif;color:#F6EFE5;position:relative;background:#21160F}
.mono{font-family:'IBM Plex Mono',monospace;font-weight:600;letter-spacing:.16em;text-transform:uppercase}
.bebas{font-family:'Bebas Neue';line-height:.92}</style></head><body>
<div style="position:absolute;inset:0;background:url(${foto(f)}) center/cover"></div>
<div style="position:absolute;inset:0;background:linear-gradient(180deg,rgba(33,22,15,.75) 0%,rgba(33,22,15,0) 25%,rgba(33,22,15,0) 45%,rgba(33,22,15,.92) 78%,#21160F 100%)"></div>
<div class="mono" style="position:absolute;top:150px;left:72px;right:72px;display:flex;justify-content:space-between;font-size:26px"><span>Espaço Pagani</span><span>${topo}</span></div>
<div style="position:absolute;left:72px;right:72px;bottom:330px">
 <div class="bebas" style="font-size:170px">${titulo}</div>
 <div style="font-size:46px;font-weight:700;margin-top:24px;letter-spacing:-.02em">${sub}</div>
</div></body></html>`;
const cenas = [
  ['sala_poltronas','Pagani · Palhoça','Seu consultório<br/>por <span style="color:#E7A86F">R$ 49</span> a hora.','Mobiliado, com ar-condicionado, pronto hoje.'],
  ['sala_mesa','Turno fixo','A hora sai por<br/><span style="color:#E7A86F">R$ 21,87.</span>','Turno fixo: 4h por semana, mesmo dia e horário.'],
  ['corredor','Turnos 2027','Quem chega antes<br/><span style="color:#E7A86F">escolhe melhor.</span>','WhatsApp (48) 99979-2635'],
];
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1080,height:1920}});
for (let i=0;i<cenas.length;i++){await p.setContent(cena(...cenas[i]),{waitUntil:'networkidle'});await p.evaluate(()=>document.fonts.ready);
await p.screenshot({path:path.join(__dirname,'reel',`c${i+1}.png`)});}
await b.close();})();
