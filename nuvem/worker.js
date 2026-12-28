// O programa que roda na Cloudflare: entrega o jogo e atende as reclamações ao vivo. Nenhuma mensagem é guardada.
import { atender, SemCota } from "./equipe.js";
import { ESCOLHAS } from "./dados.js";
import { MODELO, cotaAcabou, pergunta, resposta } from "./modelo.js";

const MAXIMO = 600;           // letras na mensagem
const POR_DIA = 5000;         // neurônios: metade da cota grátis. A outra metade fica livre para outros projetos da mesma conta
const POR_PESSOA = 10;        // reclamações por dia
const RESERVA = 60;           // separado antes de cada caso; depois vale o gasto real
const POR_CASO = 250;         // nenhum caso gasta mais do que isto
const ESPERA = 40_000;        // milissegundos por resposta do modelo
const AVISOS = {
  dia: "A equipe já atendeu o que podia hoje. A cota grátis volta às 21h, no horário de Brasília. Enquanto isso, jogue a partida com os casos gravados.",
  pessoa: `Você já enviou ${POR_PESSOA} reclamações hoje. Volte depois das 21h, no horário de Brasília.`,
  modelo: "A IA da nuvem não respondeu. Tente de novo em um minuto.",
};

const json = (corpo, status = 200) => new Response(JSON.stringify(corpo), { status, headers: { "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff" } });
const recusar = (status, erro) => json({ erro }, status);
const cota = (env, acao, dados = {}) => env.COTA.get(env.COTA.idFromName("dia")).fetch("https://cota/", { method: "POST", body: JSON.stringify({ acao, ...dados }) }).then(r => r.json());

async function receber(request, env, ctx) {
  if (request.headers.get("Origin") !== new URL(request.url).origin) return recusar(403, "Endereço não permitido.");
  if (!request.headers.get("Content-Type")?.startsWith("application/json")) return recusar(415, "Pedido fora do formato.");
  if (Number(request.headers.get("Content-Length") ?? Infinity) > 5000) return recusar(413, "Mensagem grande demais.");
  let mensagem, numero;
  try { ({ mensagem, numero } = await request.json()) } catch { return recusar(400, "Pedido fora do formato.") }
  mensagem = typeof mensagem === "string" ? mensagem.trim() : "";
  if (mensagem.length < 5 || mensagem.length > MAXIMO) return recusar(400, `Escreva a reclamação com 5 a ${MAXIMO} letras.`);
  if (numero !== null && !ESCOLHAS.some(p => p.numero === numero)) return recusar(400, "Escolha um pedido da lista.");
  if (numero !== null && !(mensagem.match(/\d+/g) ?? []).includes(String(numero))) mensagem += ` (Pedido ${numero})`; // sem o número, a equipe só pode pedir o número

  const vaga = await cota(env, "reservar", { quem: request.headers.get("CF-Connecting-IP") ?? "local" });
  if (vaga.recusa) return recusar(429, AVISOS[vaga.recusa]);

  const { readable, writable } = new TransformStream(), saida = writable.getWriter(), letras = new TextEncoder();
  let gasto = 0, foiEmbora = false;
  const enviar = d => saida.write(letras.encode(JSON.stringify(d) + "\n")).catch(() => { foiEmbora = true });
  const gerar = async (instrucao, texto, ficha) => {
    if (foiEmbora || gasto > POR_CASO) throw new Error("caso interrompido");
    let relogio;
    try {
      const r = resposta(await Promise.race([env.AI.run(MODELO, pergunta(instrucao, texto, ficha)), new Promise((_, nao) => { relogio = setTimeout(() => nao(new Error("demorou demais")), ESPERA) })]));
      gasto += r.neuronios;
      return r.texto;
    } catch (e) { if (cotaAcabou(e)) throw new SemCota(); throw e } finally { clearTimeout(relogio) }
  };
  const trabalho = (async () => {
    let acabou = false;
    try {
      const r = await atender(mensagem, gerar, enviar, () => Date.now());
      if (r.falhas.some(f => f.includes("não respondeu"))) enviar({ erro: AVISOS.modelo });
      else enviar({ fim: true, decisao: r.proposta?.decisao ?? null, regra: r.proposta?.regra ?? null, valor: r.proposta?.valor ?? 0, pedido: r.pedido, destino: r.destino, motivo: r.encaminhar, carta: r.carta });
    } catch (e) {
      acabou = e instanceof SemCota;
      enviar({ erro: acabou ? AVISOS.dia : AVISOS.modelo });
    }
    await cota(env, "acertar", { gasto, acabou });
    await saida.close().catch(() => {});
  })();
  ctx.waitUntil(trabalho);
  return new Response(readable, { headers: { "Content-Type": "application/x-ndjson; charset=utf-8", "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff" } });
}

export default {
  async fetch(request, env, ctx) {
    const { pathname } = new URL(request.url);
    try {
      if (pathname === "/api/estado" && request.method === "GET") {
        const { recusa } = await cota(env, "ver", { quem: request.headers.get("CF-Connecting-IP") ?? "local" });
        return json({ aviso: AVISOS[recusa] ?? null, pedidos: ESCOLHAS, maximo: MAXIMO });
      }
      if (pathname === "/api/atender" && request.method === "POST") return await receber(request, env, ctx);
      if (pathname.startsWith("/api/")) return recusar(404, "Página não encontrada.");
    } catch { return recusar(500, "O programa da loja parou. Tente de novo.") }
    return env.ASSETS.fetch(request);
  },
};

/** O contador do dia. Um só no mundo todo, para o limite valer de verdade. Guarda quantas vezes cada endereço jogou,
 *  embaralhado com um segredo que muda todo dia. Tudo é apagado na virada do dia. */
export class Cota {
  constructor(estado) { this.gaveta = estado.storage }
  async fetch(request) {
    const { acao, quem, gasto = 0, acabou } = await request.json(), data = new Date().toISOString().slice(0, 10); // a Cloudflare zera a cota à meia-noite UTC
    let dia = await this.gaveta.get("dia");
    if (dia?.data !== data) dia = { data, gasto: 0, segredo: crypto.randomUUID(), vezes: {} };
    if (acao === "acertar") {
      dia.gasto = acabou ? POR_DIA : Math.max(0, dia.gasto + gasto - RESERVA);
      await this.gaveta.put("dia", dia);
      return Response.json({});
    }
    const resumo = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(dia.segredo + quem));
    const chave = [...new Uint8Array(resumo).slice(0, 8)].map(b => b.toString(16).padStart(2, "0")).join(""), vezes = dia.vezes[chave] ?? 0;
    const recusa = vezes >= POR_PESSOA ? "pessoa" : dia.gasto + RESERVA > POR_DIA ? "dia" : null;
    if (acao === "reservar" && !recusa) {
      dia.vezes[chave] = vezes + 1; dia.gasto += RESERVA;
      await this.gaveta.put("dia", dia);
    }
    return Response.json({ recusa });
  }
}
