const { chromium } = require('playwright');
const path = require('path'); const fs = require('fs');
const FONTS = `<link href="https://fonts.googleapis.com/css2?family=Inter+Tight:wght@700;800&family=IBM+Plex+Mono:wght@600&family=Bebas+Neue&display=swap" rel="stylesheet">`;
const foto = (n) => 'data:image/jpeg;base64,' + fs.readFileSync(path.join(__dirname, 'fotos', n + '.jpg')).toString('base64');
const CSS = `*{margin:0;padding:0;box-sizing:border-box}body{width:1080px;height:1920px;overflow:hidden;font-family:'Inter Tight',sans-serif}
.s{position:relative;width:1080px;height:1920px;overflow:hidden;background:#2A1C14;color:#F6EFE5}
.mono{font-family:'IBM Plex Mono',monospace;font-weight:600;letter-spacing:.16em;text-transform:uppercase}
.bebas{font-family:'Bebas Neue';line-height:.9}
.tag{display:inline-block;background:#A9622F;color:#21160F;padding:12px 22px;font-size:28px}`;
const itens = [
  ['sala_poltronas', 'Sala de atendimento', 'Poltronas, tapete e<br/>iluminação de apoio'],
  ['sala_mesa', 'Vista aberta', 'Luz natural e<br/>ar-condicionado'],
  ['corredor', 'Área comum', 'Recepção, copa e<br/>monitoramento 24h'],
  ['quadros', 'Detalhes', 'Um ambiente que<br/>acolhe'],
  ['plantas', 'Pronta hoje', 'Traga só você'],
];
const story = ([f, tag, titulo], i) => `<div class="s">
  <div style="position:absolute;inset:0;background:url(${foto(f)}) center/cover"></div>
  <div style="position:absolute;inset:0;background:linear-gradient(180deg,rgba(33,22,15,.65) 0%,rgba(33,22,15,0) 18%,rgba(33,22,15,0) 55%,rgba(33,22,15,.9) 82%,#21160F 100%)"></div>
  <div style="position:absolute;top:120px;left:72px;right:72px;display:flex;justify-content:space-between" class="mono"><span style="font-size:26px">Ambiente</span><span style="font-size:26px;opacity:.8">0${i + 1} / 05</span></div>
  <div style="position:absolute;left:72px;right:72px;bottom:230px">
    <div class="tag mono">${tag}</div>
    <div class="bebas" style="font-size:130px;margin-top:26px">${titulo}</div>
    <div class="mono" style="font-size:24px;margin-top:30px;opacity:.85">Pagani · Palhoça · (48) 99979-2635</div>
  </div></div>`;
const capa = `<div class="s" style="background:#2A1C14;display:flex;align-items:center;justify-content:center">
  <div style="width:620px;height:620px;border-radius:50%;background:#A9622F;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:24px">
    <svg width="200" height="200" viewBox="0 0 24 24" fill="none" stroke="#F6EFE5" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"><path d="M3 10.5 12 3l9 7.5"/><path d="M5 9.5V21h14V9.5"/><path d="M10 21v-6h4v6"/></svg>
    <div class="mono" style="font-size:44px;color:#F6EFE5">Ambiente</div></div></div>`;
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1080, height: 1920 } });
  fs.mkdirSync(path.join(__dirname, 'stories'), { recursive: true });
  const all = [...itens.map(story), capa];
  for (let i = 0; i < all.length; i++) {
    await p.setContent(`<!DOCTYPE html><html><head>${FONTS}<style>${CSS}</style></head><body>${all[i]}</body></html>`, { waitUntil: 'networkidle' });
    await p.evaluate(() => document.fonts.ready);
    const nome = i < itens.length ? `ambiente_0${i + 1}` : 'capa_destaque_ambiente';
    await p.screenshot({ path: path.join(__dirname, 'stories', nome + '.jpg'), type: 'jpeg', quality: 90 });
  }
  await b.close();
})();
