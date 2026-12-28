// A equipe da nuvem refaz a quarta prova com as respostas gravadas dos agentes. Nenhum modelo roda.
// Toda pergunta tem de ser igual, letra por letra, à que o Python fez. Uma pergunta diferente não acha resposta e o caso falha.
import { readFileSync } from "node:fs";
import { atender } from "../nuvem/equipe.js";

const raiz = new URL("../", import.meta.url), ler = c => readFileSync(new URL(c, raiz), "utf8");
const prova = JSON.parse(ler("resultados/prova4/quarta135_equipe_qwen3-4b.json"));
const mensagens = Object.fromEntries(JSON.parse(ler("casos/quarta135.json")).map(c => [c.id, c.mensagem]));
const gravadas = Object.groupBy(ler(`registros/${prova.rodada}.jsonl`).trim().split("\n").map(l => JSON.parse(l)), l => l.caso);

const naTela = Object.fromEntries(JSON.parse(ler("jogo/index.html").match(/const CASOS = (\[.*?\]), REGRAS = /s)[1]).map(c => [c.id, c.passos]));
// pedidos e políticas trabalham ao mesmo tempo: a ordem entre os dois não importa
const simples = passos => passos.map(({ agente, texto, devolveu, destino, motivo }) => JSON.stringify({ agente, texto, devolveu, destino, motivo: motivo ?? undefined }))
  .map((p, i, l) => /"(pedidos|politicas)"/.test(p) && /"(pedidos|politicas)"/.test(l[i - 1] ?? "") && l[i - 1] > p ? l[i - 1] : /"(pedidos|politicas)"/.test(p) && /"(pedidos|politicas)"/.test(l[i + 1] ?? "") && l[i + 1] < p ? l[i + 1] : p);

const diferentes = []; let perguntas = 0;
for (const certo of prova.casos) {
  const linhas = gravadas[certo.id].filter(l => "saida" in l), usadas = new Set(), problemas = [];
  const gerar = async (instrucao, texto, ficha, agente) => {
    perguntas++;
    const i = linhas.findIndex((l, i) => !usadas.has(i) && l.agente === agente && l.entrada === texto);
    if (i < 0) { problemas.push(`${agente}: pergunta diferente\n--- nuvem\n${texto}\n--- python\n${linhas.find((l, i) => !usadas.has(i) && l.agente === agente)?.entrada}`); return "{}" }
    usadas.add(i); return linhas[i].saida;
  };
  const r = await atender(mensagens[certo.id], gerar);
  if (usadas.size !== linhas.length) problemas.push(`sobraram ${linhas.length - usadas.size} respostas`);
  for (const k of ["decisao", "regra", "valor"]) if (r.proposta?.[k] !== certo.proposta?.[k]) problemas.push(`${k}: ${r.proposta?.[k]} em vez de ${certo.proposta?.[k]}`);
  for (const k of ["destino", "carta", "encaminhar"]) if (r[k] !== certo[k]) problemas.push(`${k}: ${r[k]} em vez de ${certo[k]}`);
  if (r.devolucoes !== (certo.devolucoes ?? 0)) problemas.push("devoluções");
  const a = simples(r.passos), b = simples(naTela[certo.id]), i = b.findIndex((p, i) => p !== a[i]);
  if (i >= 0 || a.length !== b.length) problemas.push(`na tela: ${a[i]}\nem vez de: ${b[i]}`);
  if (problemas.length) diferentes.push({ id: certo.id, problemas });
}
console.log(JSON.stringify({ casos: prova.casos.length, perguntas, diferentes }));
