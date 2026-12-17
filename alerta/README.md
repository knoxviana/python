# Alerta discreto

Um botão que parece comum envia para a família uma frase-código com um link de receita. Para quem
não sabe o PIN, o link é só uma receita de bolo. A família digita o PIN e vê a localização, que
atualiza a cada 15 segundos.

## Versão sem servidor (`/docs`, publicada no GitHub Pages)

Para quem só tem o celular. A localização vai criptografada com a senha da família dentro do
próprio link (AES-GCM, chave PBKDF2 de 600 mil iterações, código base58 de 49 caracteres).
Não existe servidor guardando nada.

| Endereço                     | Página                                            |
|------------------------------|---------------------------------------------------|
| `inovaprocessos.com/app`     | Botão e preferências                              |
| `inovaprocessos.com/f#...`   | Link disfarçado de foto de pôr do sol             |
| `inovaprocessos.com/r#...`   | Link disfarçado de receita                        |

1. Abra `/app` no celular. Na primeira vez ele pede destino, tipo de link, senha e frase-código,
   que ficam salvos só naquele navegador.
2. Toque no botão redondo. Com contato fixo, o WhatsApp abre na conversa. Com "escolher na hora",
   abre a tela de compartilhar do celular e dá para mandar para qualquer contato.
3. Quem recebe abre o link, digita a senha no campo de comentário ou de avaliação e aperta Enter.

A posição é a do momento do envio. Para atualizar, toque no botão de novo.
A senha deve ter pelo menos 6 caracteres e não só números: quem tiver o link pode tentar
adivinhá-la sem limite de tentativas.

### Publicação

- GitHub: Settings > Pages > Source "Deploy from a branch", pasta `/docs`. Domínio em `docs/CNAME`.
- DNS do domínio: registros A para `185.199.108.153`, `185.199.109.153`, `185.199.110.153`,
  `185.199.111.153` e CNAME `www` para `knoxviana.github.io`.

## Versão com servidor


```bash
cd alerta
npm install
cp .env.example .env   # preencha PIN_FAMILIA e TELEFONE_FAMILIAR
npm start
```

| Variável            | Uso                                                   |
|---------------------|-------------------------------------------------------|
| `PIN_FAMILIA`       | PIN que a família digita na página da receita         |
| `TELEFONE_FAMILIAR` | DDI + DDD + número, só dígitos, ex.: `5548999999999`  |
| `FRASE_CODIGO`      | Frase combinada que vai antes do link                 |
| `PORTA`             | Porta HTTP, padrão 3000                               |

### Testar no celular

O navegador do celular só libera a localização em HTTPS. Exponha o servidor local com um túnel:

```bash
cloudflared tunnel --url http://localhost:3000
```

1. Abra no celular o endereço `https://...` que o túnel mostrar.
2. Toque no botão redondo e permita a localização.
3. O WhatsApp abre com a frase e o link. Toque em Enviar.
4. Quem recebe abre o link, digita o PIN no campo "Avalie a receita" e aperta Enter.

### Como funciona

- `public/index.html`: lista de receitas com o botão "Sincronizar", que é o gatilho.
  Cria o alerta, manda a posição enquanto a página estiver aberta e abre o `wa.me`.
- `public/receita.html`: página do link. Tem tags `og:` de receita, então a prévia no WhatsApp
  mostra um bolo. PIN errado não muda nada na tela.
- `server.js`: API.

| Rota                            | Faz                                          |
|---------------------------------|----------------------------------------------|
| `GET /api/config`               | Telefone, frase e prefixo do link            |
| `POST /api/alerta`              | Cria o alerta, devolve `id` e `slug`         |
| `POST /api/alerta/:id/posicao`  | Acrescenta uma posição                       |
| `GET /api/alerta/:id`           | Posição atual, exige cabeçalho `X-Pin`       |
| `GET /receitas/:slug`           | Página disfarçada                            |

### Restrições conhecidas

- Os alertas ficam em memória e valem 24 h. Reiniciar o servidor apaga todos.
- Depois de 10 PINs errados o alerta fica bloqueado.
- A localização só atualiza enquanto a página do botão estiver aberta. Tela bloqueada ou aba
  fechada param o envio.
- O envio pelo WhatsApp exige tocar em Enviar.
- `GET /api/config` é público, então quem abrir a página do botão vê o telefone configurado.

### Testes

```bash
npm test
```
