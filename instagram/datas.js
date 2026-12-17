const { chromium } = require('playwright');
const path = require('path');
const fs = require('fs');

const FONTS = `<link href="https://fonts.googleapis.com/css2?family=Inter+Tight:wght@400;500;700;800;900&family=IBM+Plex+Mono:wght@500;600&family=Bebas+Neue&display=swap" rel="stylesheet">`;

const CSS = `
*{margin:0;padding:0;box-sizing:border-box}
:root{--f:#F6EFE5;--t:#21160F;--a:#A9622F;--a2:#F1D9C2;--esp:#2A1C14}
body{width:1080px;height:1350px;overflow:hidden}
.s{width:1080px;height:1350px;position:relative;overflow:hidden;font-family:'Inter Tight',sans-serif;color:var(--t);background:var(--f)}
.pontos{position:absolute;inset:0;background-image:radial-gradient(color-mix(in srgb,var(--t) 16%,transparent) 2px,transparent 2.4px);background-size:36px 36px;
  -webkit-mask-image:linear-gradient(115deg,transparent 35%,#000 75%);mask-image:linear-gradient(115deg,transparent 35%,#000 75%)}
.esc{background:radial-gradient(90% 70% at 70% 85%,#5A3A24 0%,var(--esp) 60%);color:#F6EFE5}
.esc .pontos{display:none}
.car{background:radial-gradient(90% 70% at 75% 80%,#BC7440 0%,#9E5A2A 65%);color:#F6EFE5}
.car .pontos{background-image:radial-gradient(rgba(255,255,255,.14) 2px,transparent 2.4px)}
.car .logo .m{background:#21160F;color:#F6EFE5}
.car .tagbox{background:#21160F;color:#F6EFE5}
.car .pilula{background:#21160F;color:#F6EFE5}
.car .ac{color:#21160F}
.mono{font-family:'IBM Plex Mono',monospace;font-weight:600;letter-spacing:.14em;text-transform:uppercase}
.cab{position:absolute;top:64px;left:72px;right:72px;display:flex;justify-content:space-between;align-items:center}
.logo{display:flex;align-items:center;gap:16px;font-weight:900;font-size:28px;letter-spacing:-.01em}
.logo .m{width:52px;height:52px;border-radius:14px;background:var(--t);color:var(--f);display:flex;align-items:center;justify-content:center;font-size:30px;font-weight:900}
.esc .logo .m{background:var(--a);color:var(--f)}
.cab .mono{font-size:22px;opacity:.75}
.pg{position:absolute;top:56px;right:72px;background:rgba(0,0,0,.55);color:#fff;border-radius:999px;padding:12px 24px;font-size:24px;font-weight:600}
.rot{font-size:26px;color:var(--a);line-height:1.5}
h1{font-weight:800;font-size:112px;line-height:.98;letter-spacing:-.045em}
h2{font-weight:800;font-size:92px;line-height:1;letter-spacing:-.04em}
.ac{color:var(--a)}
.txt{font-size:34px;line-height:1.45;opacity:.78;font-weight:500}
.pilula{display:inline-flex;align-items:center;gap:14px;background:var(--t);color:var(--f);border-radius:999px;padding:28px 46px;font-size:34px;font-weight:700;letter-spacing:-.01em}
.esc .pilula{background:var(--a)}
.rodape{position:absolute;left:72px;right:72px;bottom:64px;display:flex;justify-content:space-between;align-items:center;font-size:22px;opacity:.7}
.card{position:absolute;background:#fff;border:3px solid var(--t);border-radius:18px;padding:22px 22px 0;box-shadow:16px 16px 0 var(--a2)}
.card .leg{display:flex;justify-content:space-between;padding:20px 6px 22px;font-size:20px}
.selo{position:absolute;background:#fff;border:3px solid var(--t);border-radius:999px;padding:12px 26px;font-family:'IBM Plex Mono',monospace;font-weight:600;font-size:22px;letter-spacing:.1em;text-transform:uppercase;white-space:nowrap;box-shadow:0 8px 20px rgba(0,0,0,.08)}
.selo.lar{color:var(--a);border-color:var(--a);background:#FFF8F0;border-radius:10px}
.tagbox{display:inline-block;background:var(--a);color:var(--esp);padding:12px 22px;font-family:'IBM Plex Mono',monospace;font-weight:600;font-size:28px;letter-spacing:.2em;text-transform:uppercase}
.bebas{font-family:'Bebas Neue',sans-serif;font-weight:400;font-size:190px;line-height:.9;letter-spacing:.005em}
.check{display:flex;align-items:center;gap:22px;font-size:36px;font-weight:700;margin-top:18px;letter-spacing:-.01em}
.box{width:46px;height:46px;border:3px solid var(--t);border-radius:8px;display:flex;align-items:center;justify-content:center;flex:none;font-size:30px;line-height:1}
.box.ok{background:var(--a);border-color:var(--a);color:#fff}
.risc{text-decoration:line-through;opacity:.55;text-decoration-thickness:3px}
.numgig{font-family:'Bebas Neue',sans-serif;font-size:330px;line-height:.8;color:var(--a)}
`;

const cab = (pg) => `<div class="pontos"></div><div class="cab"><div class="logo"><div class="m">P</div>ESPAÇO PAGANI</div>${pg ? '' : '<div class="mono">@espacolocacaopagani</div>'}</div>${pg ? `<div class="pg">${pg}</div>` : ''}`;
const rod = (dir = 'PAGANI · PALHOÇA · SC') => `<div class="rodape mono"><span>@espacolocacaopagani</span><span>${dir}</span></div>`;

const porta = (w) => `<svg viewBox="0 0 520 700" style="width:${w}px;display:block">
  <rect width="520" height="700" fill="#E9DCCB"/>
  <rect x="0" y="600" width="520" height="100" fill="#D8C6B0"/>
  <rect x="110" y="70" width="300" height="540" fill="#2A1C14"/>
  <rect x="130" y="90" width="260" height="200" fill="none" stroke="#F6EFE5" stroke-opacity=".15" stroke-width="2"/>
  <rect x="130" y="310" width="260" height="280" fill="none" stroke="#F6EFE5" stroke-opacity=".15" stroke-width="2"/>
  <rect x="360" y="330" width="12" height="60" rx="6" fill="#D9A877"/>
  <g transform="translate(160,150)"><rect width="200" height="80" rx="4" fill="#D9A877"/>
  <text x="100" y="38" text-anchor="middle" font-family="Inter Tight" font-weight="800" font-size="24" fill="#2A1C14">Seu nome aqui</text>
  <text x="100" y="62" text-anchor="middle" font-family="IBM Plex Mono" font-weight="600" font-size="12" letter-spacing="2" fill="#2A1C14">CONSULTÓRIO</text></g>
  <path d="M410 70 L470 40 L470 640 L410 610Z" fill="#000" opacity=".08"/>
</svg>`;

const mapa = `<svg viewBox="0 0 820 560" style="width:820px;display:block">
  <rect width="820" height="560" fill="#EDE2D3"/>
  <g stroke="#21160F" stroke-opacity=".08" stroke-width="10" fill="none"><path d="M0 140H820M0 330H820M0 470H820M120 0V560M560 0V560M700 0V560"/></g>
  <path d="M580 0 C 640 110, 700 130, 820 120 L820 0Z" fill="#CBD9DC"/>
  <text x="720" y="62" text-anchor="middle" font-family="IBM Plex Mono" font-weight="600" font-size="18" letter-spacing="3" fill="#5C7680">BAÍA</text>
  <path d="M300 0 C 320 140, 345 260, 365 360 S 410 500, 430 560" stroke="#A9622F" stroke-width="22" fill="none" stroke-linecap="round"/>
  <path d="M300 0 C 320 140, 345 260, 365 360 S 410 500, 430 560" stroke="#F6EFE5" stroke-width="3" stroke-dasharray="16 14" fill="none"/>
  <text x="70" y="70" font-family="IBM Plex Mono" font-weight="600" font-size="20" letter-spacing="2" fill="#21160F" opacity=".6">↑ SÃO JOSÉ</text>
  <text x="560" y="250" font-family="IBM Plex Mono" font-weight="600" font-size="20" letter-spacing="2" fill="#21160F" opacity=".6">FLORIANÓPOLIS ↗</text>
  <text x="470" y="530" font-family="IBM Plex Mono" font-weight="600" font-size="20" letter-spacing="2" fill="#21160F" opacity=".6">↓ PALHOÇA CENTRO</text>
  <circle cx="440" cy="290" r="80" fill="#A9622F" opacity=".14"/>
  <g transform="translate(416,222)"><path d="M24 0C10.7 0 0 10.7 0 24c0 18 24 37 24 37s24-19 24-37C48 10.7 37.3 0 24 0z" fill="#21160F"/><circle cx="24" cy="24" r="9" fill="#D9A877"/></g>
  <rect x="482" y="270" width="150" height="50" rx="25" fill="#21160F"/><text x="557" y="303" text-anchor="middle" font-family="Inter Tight" font-weight="800" font-size="24" fill="#F6EFE5">Pagani</text>
</svg>`;

const foto = (n) => 'data:image/jpeg;base64,' + fs.readFileSync(path.join(__dirname, 'fotos', n + '.jpg')).toString('base64');
const fcard = (n, w, h, extra = '', leg = '') => `<div class="card" style="${extra};width:${w + 44}px;padding:22px 22px 0"><div style="width:${w}px;height:${h}px;background:url(${foto(n)}) center/cover;border-radius:6px"></div>${leg ? `<div class="leg mono">${leg}</div>` : '<div style="height:22px"></div>'}</div>`;
const glow = `<div style="position:absolute;left:50%;bottom:-260px;width:1100px;height:900px;transform:translateX(-50%);background:radial-gradient(closest-side,rgba(231,160,92,.55),rgba(169,98,47,.18) 55%,transparent);filter:blur(10px)"></div>`;
const natalBase = (pg, inner, extra = '') => `<div class="s esc" style="background:#1A110C">${extra}${cab(pg)}${inner}</div>`;
const CHAMP = fs.readFileSync(path.join(__dirname,'champ.svg'),'utf8');
const posts = {
  natal: [
    natalBase('1/4', `
      <div style="position:absolute;left:72px;right:72px;top:250px">
        <div class="mono" style="font-size:24px;color:#C98552">→ 25 · 12 · 2026</div>
        <div class="bebas" style="margin-top:40px;font-size:200px;color:#F6EFE5">Este ano<br/>você ouviu<br/>o que <span style="color:#C98552">ninguém<br/>mais ouviu.</span></div>
      </div>
      ${rod('Arraste →')}`),
    natalBase('2/4', `
      <div style="position:absolute;left:72px;right:72px;top:280px;font-weight:700;letter-spacing:-.03em;line-height:1.12">
        <div style="font-size:72px">Segurou silêncios longos.</div>
        <div style="font-size:72px;margin-top:54px;opacity:.82">Refez o plano de quem já tinha desistido.</div>
        <div style="font-size:72px;margin-top:54px;opacity:.64">Comemorou um quilo, uma noite inteira de sono, um <span style="color:#C98552">"hoje eu consegui".</span></div>
      </div>
      ${rod('Arraste →')}`),
    natalBase('3/4', `
      <div style="position:absolute;left:72px;right:72px;top:0;bottom:0;display:flex;align-items:center">
        <div class="bebas" style="font-size:230px;color:#F6EFE5">E quase<br/>ninguém <span style="color:#C98552">viu.</span></div>
      </div>
      ${rod('Arraste →')}`),
    `<div class="s esc" style="background:#120B07">
      <div style="position:absolute;inset:0;background:url(${foto('natal_bola')}) 50% 55%/cover"></div>
      <div style="position:absolute;inset:0;background:linear-gradient(180deg,rgba(18,11,7,.92) 0%,rgba(18,11,7,.7) 38%,rgba(18,11,7,.15) 62%,rgba(18,11,7,.55) 100%)"></div>
      ${cab('4/4')}
      <div style="position:absolute;left:72px;right:72px;top:210px;text-align:center">
        <div class="mono" style="font-size:24px;color:#E7C27D">→ Para quem cuida</div>
        <h1 style="margin-top:34px;font-size:112px;color:#F6EFE5">Hoje, quem cuida <span style="color:#E7C27D">descansa.</span></h1>
        <p class="txt" style="margin:36px auto 0;max-width:760px;color:#F6EFE5;opacity:.9">Obrigado por cada escuta, cada plano e cada recomeço que você sustentou em 2026.</p>
      </div>
      <div class="bebas" style="position:absolute;left:0;right:0;bottom:130px;text-align:center;font-size:150px;color:#F6EFE5;text-shadow:0 6px 40px rgba(0,0,0,.7)">Feliz Natal.</div>
      <div class="rodape mono" style="opacity:.75;color:#F6EFE5"><span>Espaço Pagani</span><span>Pagani · Palhoça</span></div></div>`,
  ],
  anonovo: [
    `<div class="s esc" style="background:#120B07">
      <div style="position:absolute;inset:0;background:url(${foto('ano_taca')}) 50% 40%/cover"></div>
      <div style="position:absolute;inset:0;background:linear-gradient(180deg,rgba(18,11,7,.82) 0%,rgba(18,11,7,.25) 34%,rgba(18,11,7,0) 50%,rgba(18,11,7,.55) 72%,rgba(18,11,7,.95) 100%)"></div>
      ${cab('1/5')}
      <div style="position:absolute;left:72px;right:72px;top:170px">
        <div class="tagbox" style="background:#E7C27D;color:#21160F">31 · 12 · 2026</div>
        <div class="bebas" style="margin-top:22px;font-size:240px;color:#F6EFE5;text-shadow:0 6px 40px rgba(0,0,0,.6)">Feliz <span style="color:#E7C27D">2027!</span></div>
      </div>
      <div style="position:absolute;left:72px;right:72px;bottom:140px">
        <p class="txt" style="opacity:1;color:#F6EFE5;font-size:40px;max-width:700px;text-shadow:0 2px 20px rgba(0,0,0,.6)">Que este seja o ano do <b style="color:#E7C27D">seu nome na porta.</b></p>
        <div style="margin-top:36px"><span class="pilula" style="background:#E7C27D;color:#21160F">Brinde com a gente →</span></div>
      </div>
      <div class="rodape mono"><span>@espacolocacaopagani</span><span>Arraste →</span></div></div>`,
    `<div class="s">${cab('2/5')}
      <div style="position:absolute;left:72px;right:72px;top:240px">
        <div class="rot mono">→ O que fica em 2026</div>
        <h2 style="margin-top:30px">Deixe para trás.</h2>
        <div class="check"><div class="box">✕</div><span class="risc">Atender na sala de casa</span></div>
        <div class="check"><div class="box">✕</div><span class="risc">Horário que depende dos outros</span></div>
        <div class="check"><div class="box">✕</div><span class="risc">Paciente que não acha o endereço</span></div>
        <div class="rot mono" style="margin-top:80px">→ O que entra em 2027</div>
        <h2 style="margin-top:30px">Leve <span class="ac">com você.</span></h2>
        <div class="check"><div class="box ok">✓</div><span>Agenda no seu ritmo</span></div>
        <div class="check"><div class="box ok">✓</div><span>Endereço comercial no Pagani</span></div>
        <div class="check"><div class="box ok">✓</div><span>Sala mobiliada, com ar-condicionado</span></div>
      </div>
      ${rod('Arraste →')}</div>`,
    `<div class="s esc">${cab('3/5')}
      <div style="position:absolute;left:72px;right:72px;top:280px">
        <div class="tagbox">Pergunta honesta</div>
        <div class="bebas" style="margin-top:44px;font-size:200px">Quanto<br/>custou adiar<br/><span class="ac">em 2026?</span></div>
        <p class="txt" style="margin-top:40px;max-width:820px">Cada mês sem o seu espaço é um mês de agenda limitada, consulta mais barata e paciente que não volta.</p>
      </div>
      ${rod('Arraste →')}</div>`,
    `<div class="s">${cab('4/5')}
      <div style="position:absolute;left:72px;top:250px;width:470px">
        <div class="rot mono">→ Pronta para janeiro</div>
        <h2 style="margin-top:30px;font-size:88px">Sua primeira sessão de 2027 pode ser <span class="ac">aqui.</span></h2>
        <p class="txt" style="margin-top:34px;font-size:30px">Mobiliada, com ar-condicionado, fechadura eletrônica e segurança 24h. Prefeitura e Fórum a pé.</p>
      </div>
      ${fcard('sala_poltronas', 400, 560, 'right:60px;top:300px;transform:rotate(3deg)', '<span>Sala de atendimento</span><span class="ac">Pagani</span>')}
      <div class="selo lar" style="right:300px;top:250px;transform:rotate(-6deg)">Pronta ✓</div>
      ${rod()}</div>`,
    `<div class="s car">${cab('5/5')}
      <div style="position:absolute;left:72px;right:72px;top:300px">
        <div class="tagbox">Próximo passo</div>
        <h1 style="margin-top:40px;font-size:124px">Comece o ano com <span class="ac">endereço.</span></h1>
        <p class="txt" style="margin-top:36px;max-width:760px;opacity:.9">Chame no WhatsApp e receba valores e disponibilidade da sala.</p>
        <div style="margin-top:56px"><span class="pilula">WhatsApp (48) 99979-2635 →</span></div>
        <p class="mono" style="margin-top:40px;font-size:22px;opacity:.85">Link na bio · Envie para um colega</p>
      </div>
      ${rod('Pagani · Palhoça · SC')}</div>`,
  ],
};
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1080, height: 1350 } });
  for (const [nome, slides] of Object.entries(posts)) {
    if (process.env.SO && process.env.SO !== nome) continue;
    const dir = path.join(__dirname, nome); fs.mkdirSync(dir, { recursive: true });
    for (const f of fs.readdirSync(dir)) fs.unlinkSync(path.join(dir, f));
    for (let i = 0; i < slides.length; i++) {
      await p.setContent(`<!DOCTYPE html><html><head>${FONTS}<style>${CSS}</style></head><body>${slides[i]}</body></html>`, { waitUntil: 'networkidle' });
      await p.evaluate(() => document.fonts.ready);
      await p.screenshot({ path: path.join(dir, `${String(i + 1).padStart(2, '0')}.png`) });
    }
  }
  await b.close();
})();
