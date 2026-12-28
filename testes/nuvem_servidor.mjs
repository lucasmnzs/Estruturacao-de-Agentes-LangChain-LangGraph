// O programa da nuvem, com um modelo de mentira: limites, recusas e avisos. Nada sai do computador.
import assert from "node:assert/strict";
import worker, { Cota } from "../nuvem/worker.js";
import { resposta, cotaAcabou } from "../nuvem/modelo.js";

const CASA = "https://jogo.exemplo";
const FICHAS = { // o que cada agente responderia no caso do gato
  motivo: { resumo: "gato rasgou", motivo: "dano_do_cliente", numero_pedido: 1327, desejo: "reembolso" }, fatos_importantes: { fatos_importantes: "Entregue há 6 dias.", contradicao: null },
  regras: { regras: ["R11"] }, motivo_da_decisao: { motivo_da_decisao: "dano", regra: "R11", decisao: "negar", valor: 0 },
  problema: { problema: "gato rasgou", comprou: "cortina", recebeu: "cortina", achados: [{ trecho: "meu gato rasgou", causa: "cliente_estragou" }] },
};
const certo = async (_, p) => ({ choices: [{ message: { content: "```json\n" + JSON.stringify(FICHAS[Object.keys(p.response_format.json_schema.schema.properties).find(k => FICHAS[k] && k !== "resumo")]) + "\n```" } }], usage: { prompt_tokens: 600, completion_tokens: 90 } });
function abrir(run) {
  const gaveta = new Map(), cota = new Cota({ storage: { get: async k => structuredClone(gaveta.get(k)), put: async (k, v) => void gaveta.set(k, structuredClone(v)) } });
  const env = { AI: { run }, COTA: { idFromName: n => n, get: () => ({ fetch: (u, o) => cota.fetch(new Request(u, o)) }) }, ASSETS: { fetch: async () => new Response("página") } };
  const tarefas = [], ctx = { waitUntil: t => tarefas.push(t) };
  const mandar = async (corpo, { quem = "1.1.1.1", origem = CASA } = {}) => {
    const texto = JSON.stringify(corpo), r = await worker.fetch(new Request(CASA + "/api/atender", { method: "POST", body: texto, headers: { Origin: origem, "Content-Type": "application/json", "Content-Length": String(new TextEncoder().encode(texto).length), "CF-Connecting-IP": quem } }), env, ctx);
    const linhas = (await r.text()).trim().split("\n").map(l => JSON.parse(l)); await Promise.all(tarefas);
    return { status: r.status, fim: linhas.at(-1), linhas };
  };
  return { mandar, gaveta, env, ctx, estado: async () => (await worker.fetch(new Request(CASA + "/api/estado"), env, ctx)).json() };
}
const GATO = { mensagem: "meu gato rasgou a cortina, quero o dinheiro", numero: 1327 };

{ // um caso inteiro, com JSON entre crases
  const loja = abrir(certo), r = await loja.mandar(GATO);
  assert.equal(r.status, 200); assert.equal(r.fim.decisao, "negar"); assert.equal(r.fim.regra, "R11"); assert.equal(r.fim.destino, "resposta"); assert.match(r.fim.carta, /Cortina blackout/);
  assert.ok(r.linhas.some(l => l.andando?.includes("pedidos") && l.andando.includes("politicas")), "os dois trabalham juntos");
  const dia = loja.gaveta.get("dia"), esperado = 5 * (600 * 9091 + 90 * 27273) / 1e6;
  assert.ok(Math.abs(dia.gasto - esperado) < 1e-6, `gasto ${dia.gasto}`);
  assert.ok(!JSON.stringify(dia).includes("1.1.1.1") && !JSON.stringify(dia).includes("gato"), "nem endereço nem mensagem ficam guardados");
}
{ // entradas recusadas não gastam nada
  const loja = abrir(() => assert.fail("não devia chamar a IA"));
  for (const [corpo, opcoes, status] of [[GATO, { origem: "https://outro.site" }, 403], [{ ...GATO, mensagem: "oi" }, {}, 400], [{ ...GATO, mensagem: "a".repeat(601) }, {}, 400], [{ ...GATO, mensagem: "a".repeat(6000) }, {}, 413], [{ ...GATO, numero: 11843 }, {}, 400], [{ mensagem: 5, numero: null }, {}, 400], [null, {}, 400]])
    assert.equal((await loja.mandar(corpo, opcoes)).status, status);
  assert.equal(loja.gaveta.size, 0);
}
{ // dez por pessoa, e outra pessoa continua podendo
  const loja = abrir(certo);
  for (let i = 0; i < 10; i++) assert.equal((await loja.mandar(GATO)).status, 200);
  const r = await loja.mandar(GATO); assert.equal(r.status, 429); assert.match(r.fim.erro, /10 reclamações/);
  assert.equal((await loja.mandar(GATO, { quem: "2.2.2.2" })).status, 200);
}
{ // o limite do dia
  const loja = abrir(certo); let n = 0;
  while ((await loja.mandar(GATO, { quem: String(n) })).status === 200) n++;
  assert.ok(n >= 80 && n <= 140, `${n} casos por dia`); assert.match((await loja.estado()).aviso, /21h/);
  loja.gaveta.get("dia").data = "2000-01-01"; assert.equal((await loja.estado()).aviso, null, "no dia seguinte volta");
}
{ // a cota da Cloudflare acaba no meio: avisa e fecha por hoje
  const loja = abrir(async () => { throw Object.assign(new Error("3036: You have used up your daily free allocation of 10,000 neurons"), { code: 3036 }) });
  assert.match((await loja.mandar(GATO)).fim.erro, /cota grátis/); assert.match((await loja.estado()).aviso, /cota grátis/);
}
{ // a IA cai: avisa, sem inventar decisão
  const loja = abrir(async () => { throw new Error("3040: Capacity temporarily exceeded") }), r = await loja.mandar(GATO);
  assert.match(r.fim.erro, /não respondeu/); assert.equal((await loja.estado()).aviso, null);
}
{ // resposta fora do formato: tenta de novo e chama uma pessoa
  const loja = abrir(async () => ({ response: "não sei" })), r = await loja.mandar(GATO);
  assert.equal(r.fim.destino, "pessoa"); assert.match(r.fim.motivo, /coordenador falhou 2 vezes/);
}
assert.equal(resposta({ response: { a: 1 } }).texto, '{"a":1}'); assert.ok(!cotaAcabou(new Error("3040: Capacity")));
assert.equal(await (await worker.fetch(new Request(CASA + "/"), abrir(certo).env, {})).text(), "página");
console.log("ok");
