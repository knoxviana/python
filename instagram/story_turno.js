const { chromium } = require('playwright');
const path = require('path'); const fs = require('fs');
const FONTS = `<link href="https://fonts.googleapis.com/css2?family=Inter+Tight:wght@600;700;800&family=IBM+Plex+Mono:wght@600&family=Bebas+Neue&display=swap" rel="stylesheet">`;
const dias=['Seg','Ter','Qua','Qui','Sex'];
const html = `<!DOCTYPE html><html><head>${FONTS}<style>*{margin:0;padding:0;box-sizing:border-box}
body{width:1080px;height:1920px;overflow:hidden;font-family:'Inter Tight',sans-serif;background:radial-gradient(90% 60% at 70% 80%,#5A3A24 0%,#2A1C14 60%);color:#F6EFE5;position:relative}
.mono{font-family:'IBM Plex Mono',monospace;font-weight:600;letter-spacing:.16em;text-transform:uppercase}
.bebas{font-family:'Bebas Neue';line-height:.92}
</style></head><body>
<div class="mono" style="position:absolute;top:120px;left:72px;right:72px;display:flex;justify-content:space-between;font-size:26px"><span>Novo post no feed</span><span>→</span></div>
<div style="position:absolute;top:210px;left:72px">
 <div class="mono" style="display:inline-block;background:#A9622F;color:#21160F;padding:12px 22px;font-size:26px">Turnos 2027</div>
 <div class="bebas" style="font-size:210px;margin-top:30px">Garanta<br/>o seu <span style="color:#C98552">turno.</span></div>
 <div style="font-size:50px;font-weight:800;letter-spacing:-.02em;margin-top:18px">Quem chega antes escolhe melhor.</div>
</div>
<div style="position:absolute;left:72px;right:72px;top:880px;display:flex;gap:28px">
 <div style="flex:1;background:#F6EFE5;color:#21160F;border:3px solid #21160F;border-radius:18px;padding:30px;box-shadow:12px 12px 0 #A9622F">
  <div class="mono" style="font-size:20px;color:#A9622F">Hora avulsa</div>
  <div class="bebas" style="font-size:140px;margin-top:12px">R$ 49</div>
  <div style="font-size:28px;font-weight:600;opacity:.8">por hora</div></div>
 <div style="flex:1;background:#A9622F;color:#F6EFE5;border:3px solid #21160F;border-radius:18px;padding:30px;box-shadow:12px 12px 0 #21160F">
  <div class="mono" style="font-size:20px;color:#21160F">Turno fixo · mês</div>
  <div class="bebas" style="font-size:140px;margin-top:12px">R$ 350</div>
  <div style="font-size:28px;font-weight:700">hora sai por R$ 21,87</div></div>
</div>
<div style="position:absolute;left:72px;right:72px;top:1260px;font-size:34px;font-weight:600;line-height:1.35;opacity:.9">4 horas por semana, no mesmo dia e horário, nas 4 semanas do mês. Manhã, tarde ou noite.</div>
<div style="position:absolute;left:72px;right:72px;bottom:190px">
 <div class="mono" style="font-size:26px;margin-bottom:24px">Veja os turnos disponíveis</div>
 <div style="background:#F6EFE5;color:#21160F;border-radius:999px;padding:34px 40px;font-size:54px;font-weight:800;letter-spacing:-.02em;display:flex;justify-content:space-between;align-items:center"><span>WhatsApp (48) 99979-2635</span><span>→</span></div>
 <div class="mono" style="font-size:22px;margin-top:26px;opacity:.7">Sala para alugar · Pagani · Palhoça SC</div>
</div></body></html>`;
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1080,height:1920}});
await p.setContent(html,{waitUntil:'networkidle'});await p.evaluate(()=>document.fonts.ready);
await p.screenshot({path:path.join(__dirname,'stories','story_turno_1712.jpg'),type:'jpeg',quality:90});await b.close();})();
