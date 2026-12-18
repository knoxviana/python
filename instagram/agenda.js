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
const OUT = '/home/user/python/instagram/agenda';
const cta = (cls='') => `<div style="margin-top:44px"><span class="pilula">Valores e disponibilidade →</span></div><p class="mono" style="margin-top:28px;font-size:22px;opacity:.85">WhatsApp (48) 99979-2635</p>`;
const centro = (inner) => `<div style="position:absolute;left:72px;right:72px;top:0;bottom:0;display:flex;flex-direction:column;justify-content:center">${inner}</div>`;
const pergunta = (n, t, pg) => `<div class="s">${cab(pg)}
  <div style="position:absolute;left:72px;right:72px;top:250px">
    <div class="rot mono">→ Pergunta ${n} de 5</div>
    <div class="numgig" style="margin-top:20px;font-size:300px">0${n}</div>
    <h2 style="margin-top:30px;font-size:88px">${t}</h2>
    <div style="display:flex;gap:24px;margin-top:50px"><div class="check" style="margin:0"><div class="box"></div><span>Sim</span></div><div class="check" style="margin:0"><div class="box"></div><span>Ainda não</span></div></div>
  </div>${rod('Arraste →')}</div>`;
const posts = {
  '2012': [
    `<div class="s car">${cab('1/7')}${centro(`<div class="tagbox" style="align-self:flex-start">Teste rápido · Prosperidade</div>
      <div class="bebas" style="margin-top:36px;font-size:180px;line-height:.95">Você está<br/>pronto para<br/><span class="ac">crescer?</span></div>
      <p class="txt" style="margin-top:36px;opacity:.92">5 perguntas honestas para quem cuida dos outros. Salve e responda com calma.</p>`)}${rod('Arraste →')}</div>`,
    pergunta(1, 'Sua agenda já pede um <span class="ac">horário fixo?</span>', '2/7'),
    pergunta(2, 'Você já sente que pode <span class="ac">cobrar mais?</span>', '3/7'),
    pergunta(3, 'Seus pacientes saberiam dizer <span class="ac">onde você atende?</span>', '4/7'),
    pergunta(4, 'Você tem um lugar para <span class="ac">receber parceiros?</span>', '5/7'),
    pergunta(5, 'Você acredita que <span class="ac">merece</span> o seu próprio espaço?', '6/7'),
    `<div class="s esc">${cab('7/7')}${centro(`<div class="tagbox" style="align-self:flex-start">Resultado</div>
      <h1 style="margin-top:36px;font-size:110px">Três ou mais "sim"? Você está <span class="ac">pronto.</span></h1>
      <p class="txt" style="margin-top:30px">Hora avulsa por R$ 49 ou turno fixo por R$ 350 por mês, na sala do Pagani.</p>${cta()}`)}${rod('Pagani · Palhoça · SC')}</div>`,
  ],
  '2112': [
    `<div class="s">${cab()}
      <div style="position:absolute;left:72px;top:230px;width:520px">
        <div class="rot mono">→ Detalhes que acolhem</div>
        <h1 style="margin-top:30px;font-size:110px">Cada detalhe <span class="ac">cuida.</span></h1>
        <p class="txt" style="margin-top:30px">Quadros, plantas, luz de apoio e silêncio. Um ambiente que acolhe antes da primeira palavra.</p>${cta()}
      </div>
      ${fcard('quadros', 360, 560, 'right:56px;top:330px;transform:rotate(3deg)', '<span>Ambiente</span><span class="ac">Pagani</span>')}
      <div class="selo lar" style="right:70px;top:270px;transform:rotate(-6deg)">Pronta hoje ✓</div>${rod()}</div>`,
  ],
  '2212': [
    `<div class="s esc">${cab('1/3')}${centro(`<div class="tagbox" style="align-self:flex-start">Compare antes de decidir</div>
      <div class="bebas" style="margin-top:36px;font-size:180px;line-height:.95">Casa, hora<br/>avulsa ou<br/><span class="ac">turno fixo?</span></div>
      <p class="txt" style="margin-top:30px">Qual formato combina com o seu momento.</p>`)}${rod('Arraste →')}</div>`,
    `<div class="s">${cab('2/3')}
      <div style="position:absolute;left:72px;right:72px;top:220px">
        <div class="rot mono">→ Lado a lado</div>
        ${[['Atender em casa','Sem custo de sala, mas mistura vida pessoal e trabalho e não passa a imagem de consultório.',0],
           ['Hora avulsa · R$ 49','Para começar ou atender pacientes pontuais, pagando só pelo que usa.',1],
           ['Turno fixo · R$ 350/mês','4h por semana no mesmo dia e horário. A hora sai por R$ 21,87.',2]].map(([t,d,k])=>`
        <div style="margin-top:34px;border:3px solid #21160F;border-radius:18px;padding:28px 32px;background:${k==2?'#21160F':'#fff'};color:${k==2?'#F6EFE5':'#21160F'};box-shadow:10px 10px 0 ${k==2?'#A9622F':'#F1D9C2'}">
          <div style="font-size:44px;font-weight:800;letter-spacing:-.02em">${t}</div>
          <div style="font-size:29px;font-weight:500;margin-top:10px;line-height:1.35;opacity:.85">${d}</div></div>`).join('')}
      </div>${rod('Arraste →')}</div>`,
    `<div class="s car">${cab('3/3')}${centro(`<div class="tagbox" style="align-self:flex-start">Próximo passo</div>
      <h1 style="margin-top:36px;font-size:112px">Escolha o formato e garanta o seu <span class="ac">horário.</span></h1>${cta()}`)}${rod('Pagani · Palhoça · SC')}</div>`,
  ],
  '2312': [
    `<div class="s car">${cab()}
      <div style="position:absolute;left:72px;top:220px;width:540px">
        <div class="tagbox">Antes do Natal</div>
        <div class="bebas" style="margin-top:30px;font-size:170px;line-height:.95">Garanta<br/>janeiro<br/><span class="ac">agora.</span></div>
        <p class="txt" style="margin-top:26px;opacity:.92">Turnos de manhã, tarde e noite. Quem chega antes escolhe melhor.</p>${cta()}
      </div>
      ${fcard('plantas', 330, 500, 'right:56px;top:380px;transform:rotate(4deg);color:#21160F', '<span>Janeiro</span><span class="ac" style="color:#A9622F">Seu turno</span>')}${rod()}</div>`,
  ],
  '2612': [
    `<div class="s">${cab('1/4')}${centro(`<div class="rot mono">→ Salve para consultar</div>
      <h1 style="margin-top:30px;font-size:118px">O que todo consultório <span class="ac">precisa ter.</span></h1>
      <p class="txt" style="margin-top:30px">Checklist para psicólogos e nutricionistas que vão escolher uma sala.</p>`)}${rod('Arraste →')}</div>`,
    `<div class="s esc">${cab('2/4')}
      <div style="position:absolute;left:72px;right:72px;top:240px">
        <div class="tagbox">Para o paciente</div>
        ${['Privacidade e silêncio','Poltronas confortáveis','Ar-condicionado','Recepção para aguardar','Banheiro e copa acessíveis'].map(t=>`<div class="check" style="margin-top:30px;color:#F6EFE5"><div class="box ok">✓</div><span>${t}</span></div>`).join('')}
      </div>${rod('Arraste →')}</div>`,
    `<div class="s">${cab('3/4')}
      <div style="position:absolute;left:72px;right:72px;top:240px">
        <div class="rot mono">→ Para você</div>
        ${['Endereço comercial fácil de achar','Horário fixo, sem disputa','Segurança 24h','Internet para atendimento online','Acesso rápido pela BR-101'].map(t=>`<div class="check" style="margin-top:30px"><div class="box ok">✓</div><span>${t}</span></div>`).join('')}
        <p class="txt" style="margin-top:50px">A sala do Pagani tem todos esses itens.</p>
      </div>${rod('Arraste →')}</div>`,
    `<div class="s car">${cab('4/4')}${centro(`<div class="tagbox" style="align-self:flex-start">Tudo incluso</div>
      <h1 style="margin-top:36px;font-size:112px">Pronta para você <span class="ac">atender.</span></h1>
      <p class="txt" style="margin-top:28px;opacity:.92">Hora avulsa R$ 49 ou turno fixo R$ 350 por mês.</p>${cta()}`)}${rod('Pagani · Palhoça · SC')}</div>`,
  ],
  '2712': [
    `<div class="s esc">${cab('1/4')}${centro(`<div class="tagbox" style="align-self:flex-start">Guia rápido</div>
      <div class="bebas" style="margin-top:36px;font-size:180px;line-height:.95">Qual turno<br/>combina com<br/><span class="ac">a sua agenda?</span></div>`)}${rod('Arraste →')}</div>`,
    ...[['Manhã','Para quem quer começar o dia atendendo e liberar a tarde para outros compromissos. Pacientes que preferem sessão antes do trabalho.'],
        ['Tarde','Para quem atende em outro lugar de manhã ou quer um ritmo mais tranquilo. Bom para avaliações e retornos.'],
        ['Noite','Para atender quem trabalha em horário comercial. É onde muitos pacientes conseguem encaixar a sessão.']].map(([t,d],i)=>`<div class="s">${cab(`${i+2}/4`)}
      <div style="position:absolute;left:72px;right:72px;top:250px">
        <div class="rot mono">→ Turno da ${t.toLowerCase()}</div>
        <div class="numgig" style="margin-top:20px;font-size:260px">${t}</div>
        <p class="txt" style="margin-top:36px;font-size:38px;max-width:880px">${d}</p>
        <p class="mono" style="margin-top:50px;font-size:24px;color:#A9622F">4h por semana · mesmo dia e horário · R$ 350/mês</p>
      </div>${rod(i==2?'Pagani · Palhoça · SC':'Arraste →')}</div>`),
  ],
  '2812': [
    `<div class="s car">${cab()}
      <div style="position:absolute;left:72px;top:220px;width:540px">
        <div class="tagbox">Área comum</div>
        <h1 style="margin-top:30px;font-size:104px">Seu paciente chega <span class="ac">bem recebido.</span></h1>
        <p class="txt" style="margin-top:28px;opacity:.92">Recepção, copa, banheiro, Wi-Fi, portaria e segurança 24h.</p>${cta()}
      </div>
      ${fcard('corredor', 330, 520, 'right:56px;top:360px;transform:rotate(4deg);color:#21160F', '<span>Recepção</span><span class="ac" style="color:#A9622F">Pagani</span>')}${rod()}</div>`,
  ],
  '2912': [
    `<div class="s">${cab('1/5')}${centro(`<div class="rot mono">→ Prosperidade · Fechamento de 2026</div>
      <h1 style="margin-top:30px;font-size:118px">3 perguntas para fechar o <span class="ac">seu ano.</span></h1>
      <p class="txt" style="margin-top:30px">As mesmas que você faria para um paciente.</p>`)}${rod('Arraste →')}</div>`,
    ...['O que você conquistou em 2026 e ainda não comemorou?','O que você adiou por medo de não dar conta?','Onde você quer estar atendendo daqui a um ano?'].map((q,i)=>`<div class="s ${i==1?'car':'esc'}">${cab(`${i+2}/5`)}${centro(`<div class="tagbox" style="align-self:flex-start">Pergunta ${i+1}</div>
      <h1 style="margin-top:40px;font-size:100px">${q}</h1>`)}${rod('Arraste →')}</div>`),
    `<div class="s">${cab('5/5')}${centro(`<div class="rot mono">→ Se a resposta da 3 foi "no meu espaço"</div>
      <h1 style="margin-top:30px;font-size:112px">Comece 2027 com a sua <span class="ac">sala.</span></h1>${cta()}`)}${rod('Pagani · Palhoça · SC')}</div>`,
  ],
  '3012': [
    `<div class="s esc">${cab()}
      <div style="position:absolute;left:72px;top:220px;width:560px">
        <div class="tagbox">Últimos dias de 2026</div>
        <div class="bebas" style="margin-top:30px;font-size:132px;line-height:.95">Sua agenda<br/>de janeiro<br/><span class="ac">começa hoje.</span></div>
        <p class="txt" style="margin-top:26px">Os melhores turnos vão primeiro. Escolha o seu antes da virada.</p>${cta()}
      </div>
      ${fcard('sala_poltronas', 320, 480, 'right:56px;top:420px;transform:rotate(4deg);color:#21160F', '<span>2027</span><span class="ac" style="color:#A9622F">Seu turno</span>')}${rod()}</div>`,
  ],
};
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1080, height: 1350 } });
  for (const [dia, slides] of Object.entries(posts)) {
    if (process.env.SO && process.env.SO !== dia) continue;
    const dir = path.join(OUT, dia); fs.mkdirSync(dir, { recursive: true });
    for (let i = 0; i < slides.length; i++) {
      await p.setContent(`<!DOCTYPE html><html><head>${FONTS}<style>${CSS}</style></head><body>${slides[i]}</body></html>`, { waitUntil: 'networkidle' });
      await p.evaluate(() => document.fonts.ready);
      await p.screenshot({ path: path.join(dir, `${String(i + 1).padStart(2, '0')}.jpg`), type: 'jpeg', quality: 92 });
    }
  }
  await b.close();
})();
