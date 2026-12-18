const { chromium } = require('playwright');
const path = require('path'); const fs = require('fs');
const OUT = '/home/user/python/instagram/agenda';
const FONTS = `<link href="https://fonts.googleapis.com/css2?family=Inter+Tight:wght@600;700;800&family=IBM+Plex+Mono:wght@600&family=Bebas+Neue&display=swap" rel="stylesheet">`;
const foto = n => 'data:image/jpeg;base64,' + fs.readFileSync(path.join(__dirname,'fotos',n+'.jpg')).toString('base64');
const A = s => `<span style="color:#E7A86F">${s}</span>`;
const cena = (f, topo, titulo, sub) => `<!DOCTYPE html><html><head>${FONTS}<style>*{margin:0;padding:0;box-sizing:border-box}
body{width:1080px;height:1920px;overflow:hidden;font-family:'Inter Tight',sans-serif;color:#F6EFE5;position:relative;background:#21160F}
.mono{font-family:'IBM Plex Mono',monospace;font-weight:600;letter-spacing:.16em;text-transform:uppercase}
.bebas{font-family:'Bebas Neue';line-height:.92}</style></head><body>
<div style="position:absolute;inset:0;background:url(${foto(f)}) center/cover"></div>
<div style="position:absolute;inset:0;background:linear-gradient(180deg,rgba(33,22,15,.75) 0%,rgba(33,22,15,0) 25%,rgba(33,22,15,0) 45%,rgba(33,22,15,.92) 78%,#21160F 100%)"></div>
<div class="mono" style="position:absolute;top:150px;left:72px;right:72px;display:flex;justify-content:space-between;font-size:26px"><span>Espaço Pagani</span><span>${topo}</span></div>
<div style="position:absolute;left:72px;right:72px;bottom:330px">
 <div class="bebas" style="font-size:160px">${titulo}</div>
 <div style="font-size:46px;font-weight:700;margin-top:24px;letter-spacing:-.02em">${sub}</div>
</div></body></html>`;
const Z = 'WhatsApp (48) 99979-2635';
const reels = {
  '1912': [['corredor','Localização',`Fórum e<br/>Prefeitura ${A('a pé.')}`,'Bancos, farmácias e restaurantes ao redor.'],['sala_mesa','Pagani · Palhoça',`Acesso pela<br/>${A('BR-101.')}`,'Entre Palhoça e São José.'],['sala_poltronas','Sala para alugar',`Seu endereço<br/>${A('no Pagani.')}`,Z]],
  '2012': [['sala_poltronas','Pronta',`Mobiliada.<br/>${A('Climatizada.')}`,'Poltronas, tapete, luz de apoio e ar-condicionado.'],['plantas','Pronta hoje',`Traga<br/>${A('só você.')}`,'O resto está pronto.'],['sala_mesa','Hora avulsa',`A partir de<br/>${A('R$ 49')} a hora.`,Z]],
  '2112': [['corredor','Estrutura',`Fechadura<br/>${A('eletrônica.')}`,'Sem chave física, sem complicação.'],['quadros','Área comum',`Recepção, copa<br/>${A('e Wi-Fi.')}`,'Seu paciente chega bem recebido.'],['sala_mesa','Tranquilidade',`Segurança<br/>${A('24h.')}`,Z]],
  '2212': [['sala_mesa','Faça a conta',`Hora avulsa<br/>${A('R$ 49.')}`,'Para começar sem compromisso fixo.'],['sala_poltronas','Turno fixo',`No turno, a hora<br/>sai por ${A('R$ 21,87.')}`,'4h por semana, mesmo dia e horário.'],['corredor','Turnos 2027',`Garanta<br/>${A('o seu.')}`,Z]],
  '2312': [['plantas','Para psicólogos',`Você ajuda<br/>pacientes a ${A('crescer.')}`,'Toda semana, na sua sala.'],['quadros','Prosperidade',`E ${A('você?')}`,'Já se permitiu crescer?'],['sala_poltronas','2027',`O ano da<br/>${A('sua sala.')}`,Z]],
  '2612': [['corredor','Endereço',`Paciente que<br/>chega fácil, ${A('volta.')}`,'Pagani, no coração de Palhoça.'],['sala_mesa','Confiança',`Endereço<br/>${A('comercial.')}`,'Confiança antes da primeira sessão.'],['sala_poltronas','Sala para alugar',`Seu consultório<br/>${A('no Pagani.')}`,Z]],
  '2712': [['sala_mesa','Como funciona',`Toda segunda,<br/>${A('8h ao meio-dia.')}`,'Exemplo de turno fixo.'],['sala_poltronas','Turno fixo',`O horário é seu<br/>${A('o mês todo.')}`,'Mesmo dia e horário, nas 4 semanas.'],['plantas','Turno fixo',`${A('R$ 350')}<br/>por mês.`,Z]],
  '2812': [['sala_poltronas','Identidade',`Seu nome<br/>${A('na porta.')}`,'Um lugar com o seu jeito.'],['quadros','Identidade',`Seu jeito<br/>de ${A('atender.')}`,'Pacientes, colegas e parceiros.'],['sala_mesa','2027',`Sua sala<br/>${A('te espera.')}`,Z]],
  '2912': [['plantas','Pergunta honesta',`Ainda atendendo<br/>${A('em casa?')}`,'Seu trabalho merece um consultório.'],['sala_poltronas','Pagani',`Sala pronta<br/>${A('para você.')}`,'Hora avulsa ou turno fixo.'],['corredor','2027',`Comece o ano<br/>${A('com endereço.')}`,Z]],
  '3012': [['sala_mesa','Últimos dias',`Janeiro está<br/>${A('chegando.')}`,'Sua agenda começa agora.'],['corredor','Turnos',`Os melhores<br/>turnos ${A('vão primeiro.')}`,'Manhã, tarde ou noite.'],['sala_poltronas','2027',`Garanta<br/>${A('o seu.')}`,Z]],
};
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1080,height:1920}});
fs.mkdirSync(path.join(__dirname,'reelsag'),{recursive:true});
for (const [d,cs] of Object.entries(reels)) for (let i=0;i<cs.length;i++){
 await p.setContent(cena(...cs[i]),{waitUntil:'networkidle'});await p.evaluate(()=>document.fonts.ready);
 await p.screenshot({path:path.join(__dirname,'reelsag',`${d}_c${i+1}.png`)});}
await b.close();})();
