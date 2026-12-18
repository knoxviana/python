import json, os
H = "#salaparaalugarpalhoca #consultoriopalhoca #psicologapalhoca #nutricionistapalhoca #pagani"
Z = "📲 Valores e disponibilidade pelo link da bio ou no WhatsApp (48) 99979-2635"
def L(*partes, share="Salve e envie para um colega que precisa ver isso. 👇"):
    return "\n\n".join(list(partes) + [Z, share, H])
leg = {
"1812/reel": L("Seu nome na porta. Seu jeito de atender. 🚪",
  "Sala para alugar em Palhoça, no Pagani, mobiliada e com ar-condicionado. Hora avulsa R$ 49 ou turno fixo R$ 350 por mês."),
"1912/feed": L("5 sinais de que você já precisa de um consultório próprio. Quantos você marcou? 👀",
  "Atender em casa, depender de sala emprestada, remarcar paciente porque o horário não é seu. Se você se viu aqui, é hora de ter o seu espaço.",
  "Sala para alugar em Palhoça, no Pagani, pronta para psicólogos, nutricionistas e profissionais da saúde. Com turno fixo, a agenda é sua.",
  share="Comente quantos sinais você marcou e envie para um colega. 👇"),
"1912/reel": L("Fórum e Prefeitura a pé, acesso pela BR-101, entre Palhoça e São José. 📍",
  "Consultório para alugar no Pagani, com bancos, farmácias e restaurantes ao redor. Seu paciente chega fácil."),
"2012/feed": L("Teste rápido: você está pronto para crescer? 🌱",
  "Passe os slides e responda com sinceridade. Ter a própria sala é uma decisão de carreira, não só de endereço.",
  "Sala para alugar em Palhoça, no Pagani. Hora avulsa R$ 49 ou turno fixo R$ 350 por mês.",
  share="Comente seu resultado e envie para quem precisa fazer esse teste. 👇"),
"2012/reel": L("Mobiliada. Climatizada. Traga só você. 🛋️",
  "Poltronas, tapete, luz de apoio e ar-condicionado. Sala para consultório no Pagani, Palhoça, a partir de R$ 49 a hora."),
"2112/feed": L("Cada detalhe cuida. 🌿",
  "Antes de você dizer a primeira palavra, o ambiente já acolheu o seu paciente. Luz, silêncio, conforto.",
  "Sala para psicólogos e nutricionistas em Palhoça, no Pagani, pronta para atender."),
"2112/reel": L("Fechadura eletrônica, recepção, copa, Wi-Fi e segurança 24h. 🔐",
  "Estrutura completa para o seu consultório no Pagani, Palhoça. Seu paciente chega bem recebido."),
"2212/feed": L("Casa, hora avulsa ou turno fixo? Faça a conta. 🧮",
  "Hora avulsa: R$ 49, sem compromisso fixo.\nTurno fixo: R$ 350 por mês, 4h por semana, mesmo dia e horário nas 4 semanas do mês. A hora sai por R$ 21,87.",
  "Sala para alugar em Palhoça, no Pagani, para psicólogos, nutricionistas e profissionais da saúde.",
  share="Salve para fazer a conta com calma e envie para um colega. 👇"),
"2212/reel": L("No turno fixo, a hora sai por R$ 21,87. ⏱️",
  "R$ 350 por mês, 4h por semana, sempre no mesmo dia e horário. Ou hora avulsa por R$ 49. Sala no Pagani, Palhoça."),
"2312/feed": L("Garanta janeiro agora. 📅",
  "Quem escolhe o turno antes da virada começa 2027 com agenda organizada e o melhor horário.",
  "Turno fixo R$ 350 por mês: mesmo dia e horário, todas as semanas. Sala para alugar em Palhoça, no Pagani."),
"2312/reel": L("Você ajuda pacientes a crescer. E você? 🌱",
  "2027 pode ser o ano da sua sala. Consultório para alugar no Pagani, Palhoça."),
"2612/feed": L("O que todo consultório precisa ter? ✅",
  "Salve este checklist antes de escolher a sua sala. Conforto, privacidade, localização e um horário que seja seu.",
  "A sala do Pagani, em Palhoça, já vem pronta: mobiliada, climatizada e com recepção.",
  share="Salve e envie para quem está procurando sala. 👇"),
"2612/reel": L("Paciente que chega fácil, volta. 📍",
  "Endereço comercial no coração de Palhoça, no Pagani. Confiança antes da primeira sessão."),
"2712/feed": L("Qual turno combina com a sua agenda? ☀️🌤️🌙",
  "Manhã, tarde ou noite. Você escolhe uma vez e o horário fica fixo: mesmo dia e horário, nas 4 semanas do mês. Exemplo: toda segunda, das 8h ao meio-dia.",
  "Turno fixo R$ 350 por mês. Sala para alugar em Palhoça, no Pagani.",
  share="Comente qual turno é o seu: manhã, tarde ou noite. 👇"),
"2712/reel": L("Toda segunda, das 8h ao meio-dia. O horário é seu o mês todo. 🗓️",
  "Turno fixo por R$ 350 por mês, mesmo dia e horário nas 4 semanas. Sala no Pagani, Palhoça."),
"2812/feed": L("Seu paciente chega bem recebido. ☕",
  "Recepção, copa, Wi-Fi e segurança 24h. A experiência começa na porta, não na poltrona.",
  "Sala para psicólogos e nutricionistas em Palhoça, no Pagani."),
"2812/reel": L("Seu nome na porta. Seu jeito de atender. 🚪",
  "Um lugar para receber pacientes, colegas e parceiros. Consultório para alugar no Pagani, Palhoça."),
"2912/feed": L("3 perguntas para fechar o seu ano. 📝",
  "Onde você atendeu em 2026? O que você adiou? Onde quer estar em 2027?",
  "Se a resposta for \"no meu espaço\", a sala do Pagani, em Palhoça, está pronta.",
  share="Salve, responda com calma e envie para um colega. 👇"),
"2912/reel": L("Ainda atendendo em casa? 🏠",
  "Seu trabalho merece um consultório. Comece 2027 com endereço: sala para alugar no Pagani, Palhoça, hora avulsa ou turno fixo."),
"3012/feed": L("Sua agenda de janeiro começa hoje. ⏳",
  "Os melhores turnos vão primeiro. Manhã, tarde ou noite: escolha o seu antes da virada.",
  "Turno fixo R$ 350 por mês ou hora avulsa R$ 49. Sala para alugar em Palhoça, no Pagani."),
"3012/reel": L("Janeiro está chegando. Os melhores turnos vão primeiro. 🏁",
  "Garanta o seu: sala para consultório no Pagani, Palhoça."),
"2412/feed": "Psicólogos, nutricionistas e todos que passaram 2026 cuidando dos outros: obrigado. Hoje, cuidem de vocês. 🕯️\n\nFeliz Natal.",
"2512/feed": "Você passa o ano ajudando pacientes a acreditarem que merecem mais. 🌱\n\nE você? Já se permitiu crescer?\n\nProsperar também é ter um lugar com a sua identidade, o seu nome na porta e o seu jeito de atender. Um espaço para receber pacientes, colegas e parceiros, e cuidar da sua carreira como ela merece.\n\nSala para alugar em Palhoça, no Pagani, pronta para psicólogos, nutricionistas e profissionais da saúde.\n\n📲 Valores e disponibilidade pelo link da bio ou no WhatsApp (48) 99979-2635\n\nEnvie para aquele colega que vive dizendo que \"um dia\" vai ter a própria sala. 👇\n\n" + H,
"3112/feed": "Feliz 2027! 🥂\n\nQue este seja o ano do seu nome na porta. 🚪\n\nSala para alugar em Palhoça, no Pagani, mobiliada e com ar-condicionado, pronta para consultório de psicólogo, nutricionista e profissionais da saúde.\n\nDeixe em 2026 a sala de casa e o horário que depende dos outros. Comece o ano com endereço comercial, agenda no seu ritmo e Prefeitura e Fórum a pé.\n\n" + Z.replace("Valores","Consulte valores") + "\n\nEnvie para um colega que prometeu ter o próprio consultório em 2027. 👇\n\n" + H,
}
for k, v in leg.items():
    assert "—" not in v and "–" not in v and "simples" not in v.lower(), k
    d, t = k.split("/")
    open(f"agenda/{d}/leg_{t}.txt", "w").write(v + "\n")
# agenda
def n(d): return sorted(f for f in os.listdir(f"agenda/{d}") if f[:2].isdigit() and f.endswith(".jpg"))
it = []
def add(dia, hora, tipo, files, legenda=None):
    it.append({"id": f"{dia}-{hora:02d}-{tipo}-{files[0].split('/')[-1]}", "quando": f"2026-12-{dia[:2]}T{hora:02d}:00:00-03:00",
               "tipo": tipo, "files": [f"{dia}/{f}" for f in files], "legenda": f"{dia}/{legenda}" if legenda else None})
add("1812", 12, "reel", ["reel_1812.mp4"], "leg_reel.txt")
add("1812", 12, "story", ["story_1812_12.jpg"])
add("1812", 18, "story", ["story_1812_18.jpg"])
for dia in ["1912","2012","2112","2212","2312","2612","2712","2812","2912","3012"]:
    fs = n(dia)
    add(dia, 7, "carousel" if len(fs) > 1 else "image", fs, "leg_feed.txt")
    add(dia, 7, "story", ["story1.jpg"])
    add(dia, 12, "reel", ["reel.mp4"], "leg_reel.txt")
    add(dia, 12, "story", ["story2.jpg"])
    add(dia, 18, "story", ["story3.jpg"])
add("2412", 7, "carousel", n("2412"), "leg_feed.txt")
add("2412", 18, "story", ["story1.jpg"])
add("2512", 7, "carousel", n("2512"), "leg_feed.txt")
add("2512", 7, "story", ["story1.jpg"])
add("2512", 18, "story", ["story2.jpg"])
add("3112", 7, "story", ["story1.jpg"])
add("3112", 12, "carousel", n("3112"), "leg_feed.txt")
add("3112", 12, "story", ["story2.jpg"])
it.sort(key=lambda x: x["quando"])
json.dump(it, open("agenda/agenda.json", "w"), ensure_ascii=False, indent=1)
print(len(it), "itens")
