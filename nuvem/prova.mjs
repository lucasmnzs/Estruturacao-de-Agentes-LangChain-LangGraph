// A equipe da nuvem faz a quarta prova. Gasta a cota grátis da Cloudflare, então para antes do limite e continua de onde parou.
//   node nuvem/prova.mjs            até 4000 neurônios
//   node nuvem/prova.mjs 6000       até 6000
// Precisa das variáveis CLOUDFLARE_ACCOUNT_ID e CLOUDFLARE_API_TOKEN no terminal. Elas não são gravadas nem mostradas.
import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { atender, SemCota } from "./equipe.js";
import { MODELO, cotaAcabou, pergunta, resposta } from "./modelo.js";

const { CLOUDFLARE_ACCOUNT_ID: conta, CLOUDFLARE_API_TOKEN: chave } = process.env, limite = Number(process.argv[2] ?? 4000), JUNTOS = 4;
if (!conta || !chave) { console.error("Faltam as variáveis CLOUDFLARE_ACCOUNT_ID e CLOUDFLARE_API_TOKEN neste terminal."); process.exit(1) }
if (!(limite > 0 && limite <= 9000)) { console.error("O limite vai de 1 a 9000 neurônios. A cota grátis do dia é 10000."); process.exit(1) }
const raiz = new URL("../", import.meta.url), ler = c => JSON.parse(readFileSync(new URL(c, raiz), "utf8"));
const saida = new URL("resultados/nuvem/quarta135_equipe_gemma-4-26b.json", raiz); mkdirSync(new URL(".", saida), { recursive: true });
const certas = Object.fromEntries(ler("resultados/prova4/quarta135_equipe_qwen3-4b.json").casos.map(c => [c.id, c.certa])), todos = ler("casos/quarta135.json");
const feito = existsSync(saida) ? JSON.parse(readFileSync(saida, "utf8")) : { modelo: MODELO, neuronios: 0, casos: [] };
const faltam = todos.filter(c => !feito.casos.some(f => f.id === c.id));
let gasto = 0, parar = null;

async function resolver(c) {
  let doCaso = 0; const inicio = performance.now();
  const gerar = async (instrucao, texto, ficha) => {
    const r = await fetch(`https://api.cloudflare.com/client/v4/accounts/${conta}/ai/v1/chat/completions`, { method: "POST", signal: AbortSignal.timeout(40_000), headers: { Authorization: `Bearer ${chave}`, "Content-Type": "application/json" }, body: JSON.stringify({ model: MODELO, ...pergunta(instrucao, texto, ficha) }) });
    if (!r.ok) { const erro = (await r.text()).slice(0, 300); if (cotaAcabou(erro)) throw new SemCota(); throw new Error(`${r.status} ${erro}`) }
    const d = resposta(await r.json()); doCaso += d.neuronios; gasto += d.neuronios; return d.texto;
  };
  const r = await atender(c.mensagem, gerar);
  if (r.falhas.some(f => f.includes("não respondeu"))) throw new Error("a IA não respondeu"); // fora do ar não é erro da equipe: o caso fica para a próxima vez
  const certa = certas[c.id], p = r.proposta;
  return { id: c.id, decisao_certa: !!p && p.decisao === certa.decisao && p.regra === certa.regra && Math.abs(p.valor - certa.valor) < 0.01, destino_certo: r.destino === certa.destino,
    segundos: Math.round((performance.now() - inicio) / 100) / 10, neuronios: Math.round(doCaso * 10) / 10, chamadas: r.chamadas, certa, proposta: p, carta: r.carta, destino: r.destino, encaminhar: r.encaminhar, devolucoes: r.devolucoes, falhas: r.falhas };
}
async function trabalhar() {
  while (faltam.length && !parar) {
    if (gasto >= limite) { parar = "chegou ao limite escolhido"; break }
    const c = faltam.shift();
    try {
      const r = await resolver(c); feito.casos.push(r); feito.neuronios += r.neuronios;
      feito.casos.sort((a, b) => a.id.localeCompare(b.id)); writeFileSync(saida, JSON.stringify(feito, null, 1));
      console.log(c.id, r.decisao_certa ? "CERTO " : "ERRADO", p(r.proposta), "->", r.destino, `${r.segundos} s`);
    } catch (e) { parar = e instanceof SemCota ? "a cota grátis do dia acabou" : `${c.id}: ${e.message}` }
  }
}
const p = x => x ? `${x.decisao} ${x.valor} ${x.regra}` : "sem proposta";
await Promise.all(Array.from({ length: JUNTOS }, trabalhar));
const n = feito.casos.length;
console.log(`\n${parar ? `Parou: ${parar}. ` : ""}Feitos ${n} de ${todos.length}. Certos: ${feito.casos.filter(c => c.decisao_certa).length}. Gasto agora: ${Math.round(gasto)} neurônios.${n < todos.length ? " Rode de novo para continuar." : ""}`);
