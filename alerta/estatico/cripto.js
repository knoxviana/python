// Cifra a localização com a senha da família e gera um código só com letras e números.
// Sem _ - * ~ no código: o WhatsApp usa esses caracteres para formatar texto e quebra o link.
const Cripto = (() => {
  const ITERACOES = 600000;
  const TAM_SALT = 12;
  // Cada link tem salt aleatório, logo uma chave nova. Com chave de uso único o IV pode ser fixo.
  const IV = new Uint8Array(12);
  const TAM_TAG = 96;
  const INICIO = Date.UTC(2026, 0, 1);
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

  // 12 bytes: latitude e longitude x 1e5 (4 + 4), precisão em 10 m (1), minuto desde 2026 (3).
  // Sem posição, latitude vira um valor impossível.
  const SEM_POSICAO = -2147483648;

  function empacotar({ latitude, longitude, precisao }) {
    const v = new DataView(new ArrayBuffer(12));
    const temPosicao = Number.isFinite(latitude) && Number.isFinite(longitude);
    v.setInt32(0, temPosicao ? Math.round(latitude * 1e5) : SEM_POSICAO);
    v.setInt32(4, temPosicao ? Math.round(longitude * 1e5) : 0);
    v.setUint8(8, Math.min(255, Math.round((precisao ?? 0) / 10)));
    const minuto = Math.floor((Date.now() - INICIO) / 60000);
    v.setUint16(9, minuto >>> 8);
    v.setUint8(11, minuto & 255);
    return new Uint8Array(v.buffer);
  }

  function desempacotar(bytes) {
    const v = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
    const horario = INICIO + ((v.getUint16(9) << 8) + v.getUint8(11)) * 60000;
    if (v.getInt32(0) === SEM_POSICAO) return { horario };
    return {
      latitude: v.getInt32(0) / 1e5,
      longitude: v.getInt32(4) / 1e5,
      precisao: v.getUint8(8) * 10,
      horario,
    };
  }

  async function cifrar(posicao, senha) {
    const salt = crypto.getRandomValues(new Uint8Array(TAM_SALT));
    const chave = await chaveDe(senha, salt, "encrypt");
    const ct = new Uint8Array(await crypto.subtle.encrypt(
      { name: "AES-GCM", iv: IV, tagLength: TAM_TAG }, chave, empacotar(posicao)
    ));
    const tudo = new Uint8Array(TAM_SALT + ct.length);
    tudo.set(salt, 0);
    tudo.set(ct, TAM_SALT);
    return base58(tudo);
  }

  async function decifrar(codigo, senha) {
    const tudo = deBase58(codigo);
    const salt = tudo.slice(0, TAM_SALT);
    const ct = tudo.slice(TAM_SALT);
    const chave = await chaveDe(senha, salt, "decrypt");
    return desempacotar(new Uint8Array(await crypto.subtle.decrypt(
      { name: "AES-GCM", iv: IV, tagLength: TAM_TAG }, chave, ct
    )));
  }

  return { cifrar, decifrar };
})();
