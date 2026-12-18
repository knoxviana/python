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
const posts = {
  foto_vista: [
    `<div class="s car">${cab()}
      <div style="position:absolute;left:72px;right:72px;top:180px">
        <div class="tagbox">Ambiente</div>
        <div class="bebas" style="margin-top:28px;font-size:136px">Luz natural.<br/><span class="ac">Vista aberta.</span></div>
      </div>
      ${fcard('sala_mesa', 540, 560, 'left:72px;top:560px;transform:rotate(-2.5deg);color:#21160F;box-shadow:16px 16px 0 #21160F', '<span>Pagani · Palhoça</span><span style="color:#A9622F">Mobiliada</span>')}
      <div class="selo" style="left:700px;top:560px;transform:rotate(5deg);color:#21160F;font-size:20px">Ar-condicionado ✓</div>
      <div style="position:absolute;left:700px;right:60px;top:680px">
        <p class="txt" style="font-size:30px;opacity:.95;line-height:1.4">Um consultório que acalma antes da primeira palavra.</p>
        <div class="mono" style="margin-top:40px;font-size:20px;line-height:1.7;opacity:.9">→ Mobiliada<br/>→ Climatizada<br/>→ Segurança 24h</div>
        <div style="margin-top:44px"><span class="pilula" style="font-size:28px;padding:22px 34px;white-space:nowrap">Ver valores →</span></div>
      </div>
      ${rod('WhatsApp (48) 99979-2635')}</div>`,
  ],
  tour: [
    `<div class="s esc">
      <div style="position:absolute;inset:0;background:url(${foto('sala_poltronas')}) center 40%/cover"></div>
      <div style="position:absolute;inset:0;background:linear-gradient(180deg,rgba(42,28,20,.55) 0%,rgba(42,28,20,0) 22%,rgba(42,28,20,0) 42%,rgba(42,28,20,.92) 72%,#2A1C14 100%)"></div>
      ${cab()}
      <div style="position:absolute;left:72px;right:72px;bottom:170px">
        <div class="tagbox">Por dentro da sala</div>
        <div class="bebas" style="margin-top:28px;font-size:150px">Pronta para você<br/><span class="ac">atender hoje.</span></div>
      </div>
      ${rod('Arraste →')}</div>`,

    `<div class="s">${cab()}
      <div style="position:absolute;left:72px;top:200px;width:470px">
        <div class="rot mono">→ Ambiente acolhedor</div>
        <h2 style="margin-top:26px;font-size:80px">Conforto que o paciente <span class="ac">sente.</span></h2>
        <div style="margin-top:44px">
          ${['Ar-condicionado','Piso vinílico com conforto acústico','Iluminação de apoio','Poltronas e tapete'].map(t=>`<div class="check" style="font-size:29px;margin-top:16px;align-items:flex-start"><div class="box ok" style="width:38px;height:38px;font-size:22px;margin-top:2px">✓</div><span>${t}</span></div>`).join('')}
        </div>
      </div>
      ${fcard('sala_mesa', 400, 600, 'right:56px;top:250px;transform:rotate(3deg)', '<span>Sala mobiliada</span><span class="ac">Vista aberta</span>')}
      <div class="selo lar" style="right:300px;top:960px;transform:rotate(-5deg)">Pronta para uso ✓</div>
      ${rod('Arraste →')}</div>`,

    `<div class="s car">${cab()}
      <div style="position:absolute;left:72px;right:72px;top:190px">
        <div class="tagbox">Detalhes</div>
        <div class="bebas" style="margin-top:28px;font-size:130px">O cuidado está<br/><span class="ac">nos detalhes.</span></div>
      </div>
      ${fcard('quadros', 380, 470, 'left:80px;top:610px;transform:rotate(-4deg);color:#21160F;box-shadow:14px 14px 0 #21160F', '<span>Decoração</span><span style="color:#A9622F">Acolhedora</span>')}
      ${fcard('plantas', 380, 470, 'right:80px;top:560px;transform:rotate(3deg);color:#21160F;box-shadow:14px 14px 0 #21160F', '<span>Ambiente</span><span style="color:#A9622F">Leve</span>')}
      ${rod('Arraste →')}</div>`,

    `<div class="s">${cab()}
      ${fcard('corredor', 400, 620, 'left:60px;top:230px;transform:rotate(-3deg)', '<span>Área comum</span><span class="ac">Monitorada</span>')}
      <div style="position:absolute;left:560px;right:72px;top:230px">
        <div class="rot mono">→ Estrutura de apoio</div>
        <h2 style="margin-top:26px;font-size:76px">Seu paciente bem <span class="ac">recebido.</span></h2>
        <div style="margin-top:40px">
          ${['Recepção montada','Copa e banheiro','Wi-Fi grátis','Fechadura eletrônica, sem chave física'].map(t=>`<div class="check" style="font-size:28px;margin-top:16px;align-items:flex-start"><div class="box ok" style="width:38px;height:38px;font-size:22px;margin-top:2px">✓</div><span>${t}</span></div>`).join('')}
        </div>
      </div>
      <div class="selo" style="left:330px;top:960px;transform:rotate(5deg)">Segurança 24h ✓</div>
      ${rod('Arraste →')}</div>`,

    `<div class="s esc">${cab()}
      <div style="position:absolute;left:72px;right:72px;top:190px">
        <div class="tagbox">Endereço com autoridade</div>
        <div class="bebas" style="margin-top:28px;font-size:140px">Tudo a pé.<br/><span class="ac">No coração<br/>de Palhoça.</span></div>
        <div class="chips" style="margin-top:44px;display:flex;flex-wrap:wrap;gap:16px">
          ${['Prefeitura','Fórum','Bancos','Farmácias','Restaurantes','Padarias'].map(t=>`<div style="border:2px solid #D9A877;color:#F6EFE5;border-radius:999px;padding:16px 30px;font-size:28px;font-weight:700">${t}</div>`).join('')}
        </div>
        <p class="txt" style="margin-top:44px;max-width:860px">Portaria, segurança 24h e monitoramento por vídeo. Privacidade e tranquilidade em qualquer horário.</p>
      </div>
      ${rod('Arraste →')}</div>`,

    `<div class="s">${cab()}
      <div style="position:absolute;left:72px;top:240px;width:540px">
        <div class="rot mono">→ Próximo passo</div>
        <h1 style="margin-top:30px;font-size:100px">Agende sua <span class="ac">visita.</span></h1>
        <p class="txt" style="margin-top:32px">Venha conhecer a sala pessoalmente, sem compromisso.</p>
        <div style="margin-top:50px"><span class="pilula">Link na bio →</span></div>
        <p class="mono" style="margin-top:36px;font-size:24px;opacity:.85">WhatsApp (48) 99979-2635</p>
      </div>
      ${fcard('sala_poltronas', 340, 500, 'right:56px;top:300px;transform:rotate(4deg)', '<span>Pagani</span><span class="ac">Disponível</span>')}
      ${rod()}</div>`,
  ],
  pronta_cafe: [
    `<div class="s esc">${cab()}
      <div style="position:absolute;left:72px;right:72px;top:190px">
        <div class="tagbox">Pronta para trabalhar</div>
        <div class="bebas" style="margin-top:34px;font-size:156px">Traga só você.<br/><span class="ac">O resto está<br/>pronto.</span></div>
      </div>
      <p class="txt" style="position:absolute;left:72px;top:745px;width:480px;font-size:32px;opacity:.95">Chegue, abra a porta e atenda no mesmo dia.</p>
      <div style="position:absolute;right:72px;top:760px"><span class="pilula">Ver valores →</span></div>
      <div class="card" style="left:72px;right:72px;top:900px;transform:rotate(-1.2deg);color:#21160F;padding:30px 36px 6px;background:#F6EFE5;box-shadow:14px 14px 0 #A9622F">
        <div style="display:flex;justify-content:space-between;align-items:baseline"><div style="font-weight:800;font-size:38px;letter-spacing:-.03em">Sala completa.</div><div class="mono" style="font-size:20px;color:#A9622F">→ Já incluso</div></div>
        <div style="display:grid;grid-template-columns:1fr 1fr;column-gap:30px;margin-top:6px">
        ${['Toda mobiliada','Fechadura eletrônica','Ar-condicionado','Recepção, copa e Wi-Fi','Armário planejado','Segurança 24h'].map(t=>`<div class="check" style="font-size:27px;margin-top:14px"><div class="box ok" style="width:36px;height:36px;font-size:22px">✓</div><span>${t}</span></div>`).join('')}
        </div>
        <div class="leg mono" style="margin-top:12px"><span>Pagani · Palhoça</span><span style="color:#A9622F">Pronta hoje</span></div>
      </div>
      ${rod('WhatsApp (48) 99979-2635')}</div>`,
  ],
  pronta: [
    `<div class="s car">${cab()}
      <div style="position:absolute;left:72px;right:72px;top:190px">
        <div class="tagbox">Pronta para trabalhar</div>
        <div class="bebas" style="margin-top:34px;font-size:156px">Traga só você.<br/><span class="ac">O resto está<br/>pronto.</span></div>
      </div>
      <p class="txt" style="position:absolute;left:72px;top:745px;width:480px;font-size:32px;opacity:.95">Chegue, abra a porta e atenda no mesmo dia.</p>
      <div style="position:absolute;right:72px;top:760px"><span class="pilula">Valores e disponibilidade →</span></div>
      <div class="card" style="left:72px;right:72px;top:900px;transform:rotate(-1.2deg);color:#21160F;padding:30px 36px 6px;background:#F6EFE5;box-shadow:14px 14px 0 #21160F">
        <div style="display:flex;justify-content:space-between;align-items:baseline"><div style="font-weight:800;font-size:38px;letter-spacing:-.03em">Sala completa.</div><div class="mono" style="font-size:20px;color:#A9622F">→ Já incluso</div></div>
        <div style="display:grid;grid-template-columns:1fr 1fr;column-gap:30px;margin-top:6px">
        ${['Toda mobiliada','Fechadura eletrônica','Ar-condicionado','Recepção, copa e Wi-Fi','Armário planejado','Segurança 24h'].map(t=>`<div class="check" style="font-size:27px;margin-top:14px"><div class="box ok" style="width:36px;height:36px;font-size:22px">✓</div><span>${t}</span></div>`).join('')}
        </div>
        <div class="leg mono" style="margin-top:12px"><span>Pagani · Palhoça</span><span style="color:#A9622F">Pronta hoje</span></div>
      </div>
      ${rod('WhatsApp (48) 99979-2635')}</div>`,
  ],
  desafio2027: [
    `<div class="s esc">${cab()}
      <div style="position:absolute;left:72px;right:72px;top:200px">
        <div class="tagbox">Desafio 2027</div>
        <div class="bebas" style="margin-top:36px;font-size:168px">Em 2027,<br/>você atende<br/><span class="ac">onde?</span></div>
        <p class="txt" style="margin-top:30px;max-width:560px;font-size:32px">Mais um ano na sala de casa ou o ano do seu consultório. A escolha começa agora.</p>
        <div style="margin-top:48px"><span class="pilula">Aceito o desafio →</span></div>
        <p class="mono" style="margin-top:34px;font-size:22px;opacity:.8">Link na bio · WhatsApp (48) 99979-2635</p>
      </div>
      <div class="card" style="right:56px;top:640px;width:400px;transform:rotate(4deg);color:#21160F;padding:34px 34px 10px;background:#F6EFE5">
        <div class="mono" style="font-size:20px;color:#A9622F">→ Metas 2027</div>
        <div style="font-weight:800;font-size:44px;letter-spacing:-.03em;margin:10px 0 18px">Meu ano.</div>
        <div class="check" style="font-size:26px;margin-top:14px"><div class="box" style="width:38px;height:38px;font-size:24px"></div><span>Agenda cheia</span></div>
        <div class="check" style="font-size:26px;margin-top:14px"><div class="box" style="width:38px;height:38px;font-size:24px"></div><span>Cobrar o que valho</span></div>
        <div class="check" style="font-size:26px;margin-top:14px"><div class="box ok" style="width:38px;height:38px;font-size:24px">✓</div><span>Meu nome na porta</span></div>
        <div class="leg mono" style="margin-top:18px"><span>Pagani</span><span class="ac">Palhoça</span></div>
      </div>
      <div class="selo lar" style="right:300px;top:600px;transform:rotate(-6deg)">Começa hoje ✓</div>
      ${rod('Pagani · Palhoça · SC')}</div>`,
  ],
  disponivel: [
    `<div class="s">${cab()}
      <div style="position:absolute;left:72px;top:330px;width:540px">
        <div class="rot mono">→ Disponível agora ·<br/>Pagani, Palhoça</div>
        <h1 style="margin-top:34px;font-size:104px">Sala <span class="ac">disponível.</span></h1>
        <p class="txt" style="margin-top:36px">Consultório para psicólogos, nutricionistas e profissionais da saúde que querem um endereço próprio.</p>
        <div style="margin-top:56px"><span class="pilula">Valores e disponibilidade →</span></div>
        <p class="mono" style="margin-top:40px;font-size:24px;opacity:.85">WhatsApp (48) 99979-2635</p>
      </div>
      <div class="card" style="right:60px;top:440px;width:380px;transform:rotate(3deg)">${porta(330)}<div class="leg mono"><span>Pagani</span><span class="ac">Disponível</span></div></div>
      <div class="selo lar" style="right:40px;top:370px;transform:rotate(-5deg)">Pronta para uso ✓</div>
      <div class="selo" style="right:250px;top:1040px;transform:rotate(4deg)">Acesso BR-101 ✓</div>
      ${rod('WhatsApp (48) 99979-2635')}</div>`,
  ],
  localizacao: [
    `<div class="s">${cab()}
      <div style="position:absolute;left:72px;top:230px;width:520px">
        <div class="rot mono">→ Sala para locação ·<br/>Pagani, Palhoça</div>
        <h1 style="margin-top:34px;font-size:100px">Seu nome <span class="ac">na porta.</span></h1>
        <p class="txt" style="margin-top:36px">Consultório pronto para psicólogos, nutricionistas e profissionais da saúde.</p>
        <div style="margin-top:56px"><span class="pilula">Valores e disponibilidade →</span></div>
        <p class="mono" style="margin-top:40px;font-size:22px;opacity:.7">WhatsApp (48) 99979-2635</p>
      </div>
      <div class="card" style="right:60px;top:300px;width:380px;transform:rotate(3deg)">${porta(330)}<div class="leg mono"><span>Consultório</span><span class="ac">Seu nome</span></div></div>
      <div class="selo" style="right:50px;top:240px;transform:rotate(-5deg)">Psicologia ✓</div>
      <div class="selo" style="right:40px;top:870px;transform:rotate(5deg)">Nutrição ✓</div>
      ${rod('Arraste →')}</div>`,

    `<div class="s">${cab()}
      <div style="position:absolute;left:72px;top:210px;right:72px">
        <div class="rot mono">→ Localização</div>
        <h2 style="margin-top:28px">No coração <span class="ac">do Pagani.</span></h2>
      </div>
      <div class="card" style="left:110px;top:470px;width:866px;transform:rotate(-1.5deg)">${mapa}<div class="leg mono"><span>Pagani · Palhoça</span><span class="ac">Acesso pela BR-101 ✓</span></div></div>
      <div class="selo lar" style="right:70px;top:440px;transform:rotate(4deg)">Ponto estratégico</div>
      <p class="txt" style="position:absolute;left:72px;right:72px;top:1140px;font-size:30px">Entre Palhoça e São José, com acesso fácil para toda a Grande Florianópolis.</p>
      ${rod('Arraste →')}</div>`,

    `<div class="s">${cab()}
      <div style="position:absolute;left:72px;right:72px;top:220px">
        <div class="rot mono">→ Por que o endereço importa</div>
        <h2 style="margin-top:28px">Paciente que chega fácil, <span class="ac">volta.</span></h2>
        <div style="margin-top:80px">
          <div class="check"><div class="box">✕</div><span class="risc">Atender na sala de casa</span></div>
          <div class="check"><div class="box">✕</div><span class="risc">Sala emprestada, horário dos outros</span></div>
          <div class="check" style="margin-top:44px"><div class="box ok">✓</div><span>Endereço comercial que gera confiança</span></div>
          <div class="check"><div class="box ok">✓</div><span>Acesso rápido, menos faltas e atrasos</span></div>
          <div class="check"><div class="box ok">✓</div><span>Região com comércio e movimento o dia todo</span></div>
        </div>
      </div>
      ${rod('Arraste →')}</div>`,

    `<div class="s esc">${cab()}
      <div style="position:absolute;left:72px;right:72px;top:230px">
        <div class="tagbox">Para quem cuida</div>
        <div class="bebas" style="margin-top:40px">Psicologia.<br/>Nutrição.<br/><span class="ac">E você.</span></div>
        <p class="txt" style="margin-top:44px;max-width:820px">Espaço para atendimento individual, com privacidade e um ambiente que transmite confiança desde a recepção.</p>
      </div>
      ${rod('Arraste →')}</div>`,

    `<div class="s">${cab()}
      <div style="position:absolute;left:72px;top:250px;width:600px">
        <div class="rot mono">→ Próximo passo</div>
        <h1 style="margin-top:34px">Sua sala, <span class="ac">pronta.</span></h1>
        <p class="txt" style="margin-top:36px">Consulte valores e disponibilidade e coloque seu nome nessa porta.</p>
        <div style="margin-top:56px"><span class="pilula">Valores e disponibilidade →</span></div>
        <p class="mono" style="margin-top:40px;font-size:22px;opacity:.7">WhatsApp (48) 99979-2635 · Salve este post</p>
      </div>
      <div class="card" style="right:60px;top:520px;width:330px;transform:rotate(4deg)">${porta(280)}<div class="leg mono"><span>Pagani</span><span class="ac">Disponível</span></div></div>
      ${rod()}</div>`,
  ],

  sinais: [
    `<div class="s esc">${cab('1/7')}
      <div style="position:absolute;left:72px;right:72px;top:220px">
        <div class="tagbox">Para psicólogos e nutris</div>
        <div class="bebas" style="margin-top:40px;font-size:140px">5 sinais de que<br/>você já precisa<br/><span class="ac">de um consultório<br/>próprio.</span></div>
        <p class="txt" style="margin-top:44px;max-width:780px">Se você se reconhecer em três, está na hora.</p>
      </div>
      ${rod('Arraste para ver →')}</div>`,
    ...[
      ['Sua casa virou <span class="ac">consultório.</span>', 'Atender na sala de estar mistura vida pessoal e trabalho. O paciente sente, e você também.'],
      ['Você depende da <span class="ac">agenda de outro.</span>', 'Sala emprestada decide os seus horários por você. Com um turno fixo, a agenda é sua.'],
      ['"Onde você <span class="ac">atende?"</span>', 'Se a resposta ainda é "depende do dia", o paciente percebe a falta de um endereço fixo.'],
      ['Você quer <span class="ac">cobrar mais.</span>', 'Um ambiente profissional sustenta o valor da sua consulta antes mesmo de você falar.'],
      ['O sigilo virou <span class="ac">preocupação.</span>', 'Psicologia pede privacidade. Nutrição pede espaço para avaliar com calma. Os dois pedem um lugar seu.'],
    ].map(([t, c], i) => `<div class="s">${cab(`${i + 2}/7`)}
      <div style="position:absolute;left:72px;right:72px;top:250px">
        <div class="rot mono">→ Sinal 0${i + 1} de 05</div>
        <div class="numgig" style="margin-top:30px;font-size:420px">0${i + 1}</div>
        <h2 style="margin-top:40px;font-size:100px">${t}</h2>
        <p class="txt" style="margin-top:36px;max-width:880px;font-size:36px">${c}</p>
        <div class="check" style="margin-top:70px"><div class="box ok">✓</div><span>Me reconheci</span></div>
      </div>
      ${rod('Arraste →')}</div>`),
    `<div class="s">${cab('7/7')}
      <div style="position:absolute;left:72px;top:250px;width:560px">
        <div class="rot mono">→ Se reconheceu em três?</div>
        <h1 style="margin-top:34px">A porta está <span class="ac">aberta.</span></h1>
        <p class="txt" style="margin-top:36px">Sala no Pagani, em Palhoça, pronta para o seu próximo passo.</p>
        <div style="margin-top:56px"><span class="pilula">Valores e disponibilidade →</span></div>
        <p class="mono" style="margin-top:40px;font-size:22px;opacity:.7">Envie para um colega que precisa ver</p>
      </div>
      <div class="card" style="right:60px;top:640px;width:330px;transform:rotate(4deg)">${porta(280)}<div class="leg mono"><span>Pagani</span><span class="ac">Seu nome</span></div></div>
      ${rod()}</div>`,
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
    console.log(nome, slides.length);
  }
  await b.close();
})();
