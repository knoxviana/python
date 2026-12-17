import { criarApp } from "./server.js";

const porta = Number(process.env.PORTA ?? 3000);

const app = criarApp({
  pin: process.env.PIN_FAMILIA,
  telefone: process.env.TELEFONE_FAMILIAR,
  frase: process.env.FRASE_CODIGO ?? "Lembrou de regar as plantas? Olha essa receita que achei:",
});

app.listen(porta, () => console.log(`Rodando em http://localhost:${porta}`));
