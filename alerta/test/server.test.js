import { test, before, after } from "node:test";
import assert from "node:assert/strict";
import { criarApp, PREFIXO_SLUG } from "../server.js";

const PIN = "4821";
let servidor;
let base;

before(async () => {
  const app = criarApp({ pin: PIN, telefone: "5548999999999", frase: "Frase de teste:" });
  await new Promise((ok) => { servidor = app.listen(0, ok); });
  base = `http://localhost:${servidor.address().port}`;
});

after(() => servidor.close());

const json = (corpo) => ({
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(corpo),
});

async function criarAlerta(corpo = { latitude: -27.59, longitude: -48.55, precisao: 12 }) {
  const r = await fetch(`${base}/api/alerta`, json(corpo));
  assert.equal(r.status, 201);
  return r.json();
}

const consultar = (id, pin) => fetch(`${base}/api/alerta/${id}`, { headers: { "X-Pin": pin } });

test("config entrega telefone, frase e prefixo", async () => {
  const c = await (await fetch(`${base}/api/config`)).json();
  assert.deepEqual(c, { telefone: "5548999999999", frase: "Frase de teste:", prefixo: PREFIXO_SLUG });
});

test("cria alerta e a família vê a posição com o PIN certo", async () => {
  const { id, slug } = await criarAlerta();
  assert.equal(slug, PREFIXO_SLUG + id);
  const r = await consultar(id, PIN);
  assert.equal(r.status, 200);
  const dados = await r.json();
  assert.equal(dados.atual.latitude, -27.59);
  assert.equal(dados.atual.longitude, -48.55);
  assert.equal(dados.total, 1);
});

test("PIN errado responde 404, igual a alerta inexistente", async () => {
  const { id } = await criarAlerta();
  assert.equal((await consultar(id, "0000")).status, 404);
  assert.equal((await consultar("naoexiste", PIN)).status, 404);
});

test("bloqueia o alerta depois de 10 PINs errados", async () => {
  const { id } = await criarAlerta();
  for (let i = 0; i < 10; i++) await consultar(id, "0000");
  assert.equal((await consultar(id, PIN)).status, 404);
});

test("alerta sem localização é aceito e a família é avisada", async () => {
  const { id } = await criarAlerta({});
  const dados = await (await consultar(id, PIN)).json();
  assert.equal(dados.atual, null);
});

test("novas posições substituem a atual", async () => {
  const { id } = await criarAlerta();
  const r = await fetch(`${base}/api/alerta/${id}/posicao`, json({ latitude: -27.6, longitude: -48.5 }));
  assert.equal(r.status, 204);
  const dados = await (await consultar(id, PIN)).json();
  assert.equal(dados.atual.latitude, -27.6);
  assert.equal(dados.total, 2);
});

test("rejeita coordenadas inválidas", async () => {
  assert.equal((await fetch(`${base}/api/alerta`, json({ latitude: 200, longitude: 0 }))).status, 400);
  assert.equal((await fetch(`${base}/api/alerta`, json({ latitude: "x", longitude: 0 }))).status, 400);
  const { id } = await criarAlerta();
  assert.equal((await fetch(`${base}/api/alerta/${id}/posicao`, json({}))).status, 400);
});

test("a página do link parece uma receita e não vaza o mapa", async () => {
  const { slug } = await criarAlerta();
  const html = await (await fetch(`${base}/receitas/${slug}`)).text();
  assert.match(html, /og:title" content="Bolo de cenoura fofinho"/);
  assert.doesNotMatch(html, /-27\.59/);
});

test("criarApp exige PIN e telefone no formato certo", () => {
  assert.throws(() => criarApp({ pin: "", telefone: "5548999999999" }));
  assert.throws(() => criarApp({ pin: "1", telefone: "48 9999-9999" }));
});
