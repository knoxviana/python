// Cifra a localização com a senha da família e gera um código só com letras e números.
// Sem _ - * ~ no código: o WhatsApp usa esses caracteres para formatar texto e quebra o link.
const Cripto = (() => {
  const ITERACOES = 600000;
  const TAM_SALT = 12;
  const TAM_IV = 12;
  const ALFABETO = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz";

  function base58(bytes) {
    let n = 0n;
    for (const b of bytes) n = n * 256n + BigInt(b);
    let s = "";
    while (n > 0n) {
      s = ALFABETO[Number(n % 58n)] + s;
      n /= 58n;
    }
    for (const b of bytes) {
      if (b !== 0) break;
      s = "1" + s;
    }
    return s;
  }

  function deBase58(texto) {
    let n = 0n;
    for (const c of texto) {
      const v = ALFABETO.indexOf(c);
      if (v < 0) throw new Error("código inválido");
      n = n * 58n + BigInt(v);
    }
    const bytes = [];
    while (n > 0n) {
      bytes.unshift(Number(n % 256n));
      n /= 256n;
    }
    for (const c of texto) {
      if (c !== "1") break;
      bytes.unshift(0);
    }
    return Uint8Array.from(bytes);
  }

  async function chaveDe(senha, salt, uso) {
    const base = await crypto.subtle.importKey(
      "raw", new TextEncoder().encode(senha), "PBKDF2", false, ["deriveKey"]
    );
    return crypto.subtle.deriveKey(
      { name: "PBKDF2", salt, iterations: ITERACOES, hash: "SHA-256" },
      base, { name: "AES-GCM", length: 256 }, false, [uso]
    );
  }

  // 15 bytes: tem posição (1), latitude e longitude x 1e6 (4 + 4), precisão em metros (2), minuto do envio (4)
  function empacotar({ latitude, longitude, precisao }) {
    const v = new DataView(new ArrayBuffer(15));
    const temPosicao = Number.isFinite(latitude) && Number.isFinite(longitude);
    v.setUint8(0, temPosicao ? 1 : 0);
    if (temPosicao) {
      v.setInt32(1, Math.round(latitude * 1e6));
      v.setInt32(5, Math.round(longitude * 1e6));
      v.setUint16(9, Math.min(65535, Math.round(precisao ?? 0)));
    }
    v.setUint32(11, Math.floor(Date.now() / 60000));
    return new Uint8Array(v.buffer);
  }

  function desempacotar(bytes) {
    const v = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
    const horario = v.getUint32(11) * 60000;
    if (v.getUint8(0) !== 1) return { horario };
    return {
      latitude: v.getInt32(1) / 1e6,
      longitude: v.getInt32(5) / 1e6,
      precisao: v.getUint16(9),
      horario,
    };
  }

  async function cifrar(posicao, senha) {
    const salt = crypto.getRandomValues(new Uint8Array(TAM_SALT));
    const iv = crypto.getRandomValues(new Uint8Array(TAM_IV));
    const chave = await chaveDe(senha, salt, "encrypt");
    const ct = new Uint8Array(await crypto.subtle.encrypt({ name: "AES-GCM", iv }, chave, empacotar(posicao)));
    const tudo = new Uint8Array(TAM_SALT + TAM_IV + ct.length);
    tudo.set(salt, 0);
    tudo.set(iv, TAM_SALT);
    tudo.set(ct, TAM_SALT + TAM_IV);
    return base58(tudo);
  }

  async function decifrar(codigo, senha) {
    const tudo = deBase58(codigo);
    const salt = tudo.slice(0, TAM_SALT);
    const iv = tudo.slice(TAM_SALT, TAM_SALT + TAM_IV);
    const ct = tudo.slice(TAM_SALT + TAM_IV);
    const chave = await chaveDe(senha, salt, "decrypt");
    return desempacotar(new Uint8Array(await crypto.subtle.decrypt({ name: "AES-GCM", iv }, chave, ct)));
  }

  return { cifrar, decifrar };
})();
