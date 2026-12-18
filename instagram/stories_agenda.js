const { chromium } = require('playwright');
const path = require('path'); const fs = require('fs');
const OUT = '/home/user/python/instagram/agenda';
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
const topo = (a, b, c='') => `<div class="mono" style="position:absolute;top:120px;left:72px;right:72px;display:flex;justify-content:space-between;font-size:26px;${c}"><span>${a}</span><span>${b}</span></div>`;
const T7 = (titulo, f, leg) => base('#F6EFE5','#21160F', `${pontos}${topo('Novo post no feed','→')}
  <div style="position:absolute;top:220px;left:72px;right:72px;font-size:104px;font-weight:800;letter-spacing:-.045em;line-height:.98">${titulo}</div>
  <div class="card" style="position:absolute;top:800px;left:50%;width:600px;transform:translateX(-50%) rotate(-3deg)"><img src="${foto(f)}" style="width:100%;height:520px;object-fit:cover;display:block"/>
   <div class="mono" style="font-size:22px;padding-top:16px;display:flex;justify-content:space-between"><span>${leg}</span><span style="color:#A9622F">Pagani</span></div></div>
  ${zap('#21160F','#F6EFE5','Valores e disponibilidade')}`);
const T12 = (rot, titulo, sub) => base('radial-gradient(90% 60% at 70% 80%,#BC7440 0%,#9E5A2A 65%)','#F6EFE5', `${topo(rot,'→')}
  <div style="position:absolute;left:72px;right:72px;top:0;bottom:440px;display:flex;flex-direction:column;justify-content:center">
   <div class="bebas" style="font-size:210px">${titulo}</div>
   <div style="font-size:44px;font-weight:700;margin-top:34px;line-height:1.25">${sub}</div></div>
  ${zap('#21160F','#F6EFE5','Garanta o seu turno')}`);
const T18 = (rot, frase, big, semZap) => base('radial-gradient(90% 60% at 70% 80%,#5A3A24 0%,#2A1C14 60%)','#F6EFE5', `${topo(rot,'Espaço Pagani','color:#C98552')}
  <div style="position:absolute;left:72px;right:72px;top:0;bottom:${semZap?0:420}px;display:flex;flex-direction:column;justify-content:center">
   <div style="font-size:80px;font-weight:800;letter-spacing:-.04em;line-height:1.06">${frase}</div>
   <div class="bebas" style="font-size:230px;color:#C98552;margin-top:56px">${big}</div></div>
  ${semZap?'':zap('#F6EFE5','#21160F','2027 pode ser o ano da sua sala')}`);
const ac = s => `<span style="color:#A9622F">${s}</span>`;
const S = {
 '1912': [T7(`5 sinais de que você já precisa de um ${ac('consultório próprio.')}`,'corredor','Se reconheceu?'), T12('Localização','Fórum e<br/>Prefeitura<br/>a pé.','Bancos, farmácias e restaurantes ao redor da sala, no Pagani.'), T18('Para quem atende em casa','Atender em casa mistura vida pessoal e trabalho.','Você merece<br/>um consultório.')],
 '2012': [T7(`Você está pronto para ${ac('crescer?')} Faça o teste.`,'plantas','5 perguntas'), T12('Pronta hoje','Traga<br/>só você.','Mobiliada, com ar-condicionado e pronta para atender.'), T18('Prosperidade','Quem cuida dos outros também precisa de um lugar para crescer.','Seu lugar.')],
 '2112': [T7(`Cada detalhe ${ac('cuida.')}`,'quadros','Ambiente'), T12('Hora avulsa','R$ 49<br/>a hora.','Para começar sem compromisso fixo. Sala pronta no Pagani.'), T18('Para psicólogos','Seu paciente sente o ambiente antes de você falar.','Cuide<br/>do seu.')],
 '2212': [T7(`Casa, hora avulsa ou ${ac('turno fixo?')}`,'sala_mesa','Compare'), T12('Faça a conta','R$ 21,87<br/>a hora.','No turno fixo: 4h por semana, mesmo dia e horário, R$ 350 por mês.'), T18('Prosperidade','Crescer começa em acreditar.','Você<br/>acredita?')],
 '2312': [T7(`Garanta janeiro ${ac('agora.')}`,'plantas','Turnos 2027'), T12('Como funciona','Toda segunda,<br/>8h ao<br/>meio-dia.','Exemplo de turno fixo. O horário é seu nas 4 semanas do mês.'), T18('Antes do Natal','Escolha o seu turno antes da virada.','Janeiro<br/>é seu.')],
 '2412': [T18('24 · 12','Hoje, quem cuida descansa. Obrigado por cada escuta em 2026.','Feliz<br/>Natal.', true)],
 '2512': [T7(`Seu psicólogo já conversou com você sobre ${ac('prosperidade?')}`,'sala_poltronas','Novo carrossel'), T18('Prosperidade','Prosperar também é ter um lugar com o seu jeito.','2027<br/>é seu.')],
 '2612': [T7(`O que todo consultório ${ac('precisa ter.')}`,'sala_poltronas','Checklist'), T12('Área comum','Recepção,<br/>copa e<br/>Wi-Fi.','Portaria e segurança 24h. Seu paciente chega bem recebido.'), T18('Identidade','Seu nome na porta muda como você se vê.','E como<br/>te veem.')],
 '2712': [T7(`Qual turno combina com a ${ac('sua agenda?')}`,'sala_mesa','Manhã, tarde, noite'), T12('Turno fixo','R$ 350<br/>por mês.','4h por semana, no mesmo dia e horário. Manhã, tarde ou noite.'), T18('Para psicólogos','O horário fixo organiza a agenda.','E a<br/>cabeça.')],
 '2812': [T7(`Seu paciente chega ${ac('bem recebido.')}`,'corredor','Recepção'), T12('Dois formatos','R$ 49 ou<br/>R$ 350/mês.','Hora avulsa ou turno fixo. Você escolhe.'), T18('Prosperidade','Você ajuda pacientes a ocupar o próprio lugar.','Ocupe<br/>o seu.')],
 '2912': [T7(`3 perguntas para fechar o ${ac('seu ano.')}`,'quadros','Prosperidade'), T12('Pergunta 3','Onde você<br/>quer estar<br/>em 2027?','Se a resposta for "no meu espaço", a sala do Pagani está pronta.'), T18('Fechamento de 2026','O que você adiou em 2026?','Não adie<br/>2027.')],
 '3012': [T7(`Sua agenda de janeiro ${ac('começa hoje.')}`,'sala_poltronas','2027'), T12('Últimos dias','Os melhores<br/>turnos vão<br/>primeiro.','Manhã, tarde ou noite. Escolha o seu antes da virada.'), T18('Amanhã é 31','Hoje ainda dá tempo de começar 2027 com endereço.','Seu turno<br/>te espera.')],
 '3112': [T18('31 · 12','Hoje fecha um ciclo.','Amanhã,<br/>o seu.')],
};
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1080,height:1920}});
for (const [d,arr] of Object.entries(S)){fs.mkdirSync(path.join(OUT,d),{recursive:true});
 for (let i=0;i<arr.length;i++){await p.setContent(arr[i],{waitUntil:'networkidle'});await p.evaluate(()=>document.fonts.ready);
 await p.screenshot({path:path.join(OUT,d,`story${i+1}.jpg`),type:'jpeg',quality:88});}}
await b.close();})();
