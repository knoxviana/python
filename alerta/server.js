import express from "express";
import crypto from "node:crypto";
import path from "node:path";
import { fileURLToPath } from "node:url";

const PUBLICO = path.join(path.dirname(fileURLToPath(import.meta.url)), "public");

export const PREFIXO_SLUG = "bolo-de-cenoura-";
const VALIDADE_MS = 24 * 60 * 60 * 1000;
const MAX_ALERTAS = 1000;
const MAX_POSICOES = 2000;
const MAX_TENTATIVAS_PIN = 10;

function hash(texto) {
  return crypto.createHash("sha256").update(String(texto)).digest();
}

function pinConfere(recebido, esperado) {
  return crypto.timingSafeEqual(hash(recebido), hash(esperado));
}

// Aceita só números válidos de coordenada. Sem posição, devolve null.
function lerPosicao(corpo) {
  if (!corpo || typeof corpo !== "object") return undefined;
  const { latitude, longitude, precisao } = corpo;
  if (latitude === undefined && longitude === undefined) return null;
  const ok =
    Number.isFinite(latitude) && Math.abs(latitude) <= 90 &&
    Number.isFinite(longitude) && Math.abs(longitude) <= 180 &&
    (precisao === undefined || (Number.isFinite(precisao) && precisao >= 0));
  if (!ok) return undefined;
  return { latitude, longitude, precisao: precisao ?? null, horario: Date.now() };
}

export function criarApp({ pin, telefone, frase }) {
  if (!pin) throw new Error("Defina PIN_FAMILIA no .env");
  if (!/^\d{10,15}$/.test(telefone ?? "")) {
    throw new Error("TELEFONE_FAMILIAR deve ter DDI + DDD + número, só dígitos");
  }

  const alertas = new Map();

  function vigente(id) {
    const a = alertas.get(id);
    if (!a) return null;
    if (Date.now() - a.criadoEm > VALIDADE_MS) {
      alertas.delete(id);
      return null;
    }
    return a;
  }

  function limparVencidos() {
    for (const id of alertas.keys()) vigente(id);
  }

  const app = express();
  app.disable("x-powered-by");
  app.use(express.json({ limit: "2kb" }));

  app.get("/api/config", (_req, res) => {
    res.json({ telefone, frase, prefixo: PREFIXO_SLUG });
  });

  app.post("/api/alerta", (req, res) => {
    const posicao = lerPosicao(req.body);
    if (posicao === undefined) return res.sendStatus(400);

    limparVencidos();
    if (alertas.size >= MAX_ALERTAS) return res.sendStatus(503);

    const id = crypto.randomBytes(12).toString("base64url");
    alertas.set(id, {
      criadoEm: Date.now(),
      posicoes: posicao ? [posicao] : [],
      tentativasPin: 0,
    });
    console.log(`[alerta] novo ${id} ${posicao ? "com" : "sem"} localização`);
    res.status(201).json({ id, slug: PREFIXO_SLUG + id });
  });

  app.post("/api/alerta/:id/posicao", (req, res) => {
    const a = vigente(req.params.id);
    if (!a) return res.sendStatus(404);
    const posicao = lerPosicao(req.body);
    if (!posicao) return res.sendStatus(400);
    a.posicoes.push(posicao);
    if (a.posicoes.length > MAX_POSICOES) a.posicoes.shift();
    res.sendStatus(204);
  });

  // A família consulta com o PIN no cabeçalho, para ele não ficar em log de URL.
  app.get("/api/alerta/:id", (req, res) => {
    const a = vigente(req.params.id);
    if (!a || a.tentativasPin >= MAX_TENTATIVAS_PIN) return res.sendStatus(404);
    if (!pinConfere(req.get("X-Pin") ?? "", pin)) {
      a.tentativasPin++;
      return res.sendStatus(404);
    }
    a.tentativasPin = 0;
    res.json({
      criadoEm: a.criadoEm,
      atual: a.posicoes.at(-1) ?? null,
      total: a.posicoes.length,
    });
  });

  app.get("/receitas/:slug", (_req, res) => {
    res.sendFile(path.join(PUBLICO, "receita.html"));
  });

  app.use(express.static(PUBLICO, { index: "index.html" }));

  return app;
}
