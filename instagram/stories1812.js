const { chromium } = require('playwright');
const path = require('path'); const fs = require('fs');
const FONTS = `<link href="https://fonts.googleapis.com/css2?family=Inter+Tight:wght@600;700;800&family=IBM+Plex+Mono:wght@600&family=Bebas+Neue&display=swap" rel="stylesheet">`;
const foto = n => 'data:image/jpeg;base64,' + fs.readFileSync(path.join(__dirname,'fotos',n+'.jpg')).toString('base64');
const base = (bg, cor, corpo) => `<!DOCTYPE html><html><head>${FONTS}<style>*{margin:0;padding:0;box-sizing:border-box}
body{width:1080px;height:1920px;overflow:hidden;font-family:'Inter Tight',sans-serif;background:${bg};color:${cor};position:relative}
.mono{font-family:'IBM Plex Mono',monospace;font-weight:600;letter-spacing:.16em;text-transform:uppercase}
.bebas{font-family:'Bebas Neue';line-height:.92}
.pill{border-radius:999px;padding:34px 40px;font-size:54px;font-weight:800;letter-spacing:-.02em;display:flex;justify-content:space-between;align-items:center}
.card{background:#fff;border:3px solid #21160F;box-shadow:16px 16px 0 #A9622F;padding:18px;color:#21160F}
</style></head><body>${corpo}</body></html>`;
const pontos = `<div style="position:absolute;inset:0;background-image:radial-gradient(#21160F22 2px,transparent 2px);background-size:28px 28px"></div>`;
const zap = (bgp, cp, rot) => `<div style="position:absolute;left:72px;right:72px;bottom:190px">
 <div class="mono" style="font-size:26px;margin-bottom:24px">${rot}</div>
 <div class="pill" style="background:${bgp};color:${cp}"><span>WhatsApp (48) 99979-2635</span><span>→</span></div>
 <div class="mono" style="font-size:22px;margin-top:26px;opacity:.7">Sala para alugar · Pagani · Palhoça SC</div></div>`;
const s = {
  story_1812_07: base('#F6EFE5','#21160F', `${pontos}
   <div class="mono" style="position:absolute;top:120px;left:72px;right:72px;display:flex;justify-content:space-between;font-size:26px"><span>Novo post no feed</span><span>→</span></div>
   <div style="position:absolute;top:220px;left:72px;right:72px;font-size:112px;font-weight:800;letter-spacing:-.045em;line-height:.98">O lugar onde você atende <span style="color:#A9622F">fala por você.</span></div>
   <div class="card" style="position:absolute;top:760px;left:50%;width:640px;transform:translateX(-50%) rotate(-3deg)"><img src="${foto('sala_poltronas')}" style="width:100%;height:560px;object-fit:cover;display:block"/>
    <div class="mono" style="font-size:22px;padding-top:16px;display:flex;justify-content:space-between"><span>Antes da primeira palavra</span><span style="color:#A9622F">Pagani</span></div></div>
   ${zap('#21160F','#F6EFE5','Valores e disponibilidade')}`),
  story_1812_12: base('radial-gradient(90% 60% at 70% 80%,#BC7440 0%,#9E5A2A 65%)','#F6EFE5', `
   <div class="mono" style="position:absolute;top:120px;left:72px;right:72px;display:flex;justify-content:space-between;font-size:26px"><span>Faça a conta</span><span>→</span></div>
   <div style="position:absolute;top:250px;left:72px;right:72px">
    <div class="bebas" style="font-size:150px">Hora avulsa</div>
    <div class="bebas" style="font-size:300px;color:#21160F">R$ 49</div>
    <div style="height:4px;background:#21160F;opacity:.4;margin:40px 0"></div>
    <div class="bebas" style="font-size:150px">No turno fixo</div>
    <div class="bebas" style="font-size:300px;color:#21160F">R$ 21,87</div>
    <div style="font-size:38px;font-weight:700;margin-top:20px">por hora. Turno de 4h por semana, mesmo dia e horário, R$ 350 por mês.</div>
   </div>
   ${zap('#21160F','#F6EFE5','Garanta o seu turno')}`),
  story_1812_18: base('radial-gradient(90% 60% at 70% 80%,#5A3A24 0%,#2A1C14 60%)','#F6EFE5', `
   <div class="mono" style="position:absolute;top:120px;left:72px;right:72px;display:flex;justify-content:space-between;font-size:26px;color:#C98552"><span>Para psicólogos</span><span>Prosperidade</span></div>
   <div style="position:absolute;left:72px;right:72px;top:0;bottom:420px;display:flex;flex-direction:column;justify-content:center">
    <div style="font-size:84px;font-weight:800;letter-spacing:-.04em;line-height:1.05">Você ajuda seus pacientes a acreditarem que merecem mais.</div>
    <div class="bebas" style="font-size:260px;color:#C98552;margin-top:60px">E você?</div>
   </div>
   ${zap('#F6EFE5','#21160F','2027 pode ser o ano da sua sala')}`),
};
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1080,height:1920}});
for (const [n,h] of Object.entries(s)){await p.setContent(h,{waitUntil:'networkidle'});await p.evaluate(()=>document.fonts.ready);
await p.screenshot({path:path.join(__dirname,'stories',n+'.jpg'),type:'jpeg',quality:90});}
await b.close();})();
