// A equipe do arquivo equipe/grafo.py, reescrita para a nuvem. As regras e as instruções vêm do Python, em dados.js.
// Quem fala com o modelo é a função gerar(instrucao, texto, ficha, agente), que cada lugar fornece a sua.
import * as D from "./dados.js";

export const REGRA = Object.fromEntries(D.REGRAS.map(r => [r.id, r]));
export const consultarPedido = n => Object.hasOwn(D.PEDIDOS, String(n)) ? JSON.parse(D.PEDIDOS[n]) : null;
const TENTATIVAS = 2, MAX_CHAMADAS = 24;
class FalhaAgente extends Error {}
export class SemCota extends Error {}

// Escreve como o json.dumps do Python, para o modelo receber o mesmo texto nas duas versões.
const REAIS = new Set(["valor", "valor_do_produto", "frete", "valor_total_do_pedido", "valor_do_item_que_falta"]);
export function escrever(v, campo) {
  if (Array.isArray(v)) return `[${v.map(x => escrever(x)).join(", ")}]`;
  if (v && typeof v === "object") return `{${Object.entries(v).map(([k, x]) => `${JSON.stringify(k)}: ${escrever(x, k)}`).join(", ")}}`;
  if (REAIS.has(campo) && Number.isInteger(v)) return v.toFixed(1);
  return JSON.stringify(v);
}
const montarTexto = partes => Object.entries(partes).filter(([, v]) => v != null).map(([n, v]) => `${n}:\n${typeof v === "string" ? v : escrever(v)}`).join("\n\n");
const reais = v => "R$ " + v.toFixed(2).replace(".", ",").replace(/\B(?=(\d{3})+,)/g, ".");
const dias = n => n === 1 ? "1 dia" : `${n} dias`;

// ---------- a loja ----------
export function vale(regra, pedido) {
  if (!regra.situacao.includes(pedido.situacao)) return false;
  const c = regra.condicao; if (!c) return true;
  const n = pedido[c.campo];
  return (c.min == null || n >= c.min) && (c.max == null || n <= c.max);
}
const qualquer = r => r.motivo.length === 1 && r.motivo[0] === "qualquer";
const regrasDoMotivo = (motivo, pedido) => D.REGRAS.filter(r => (qualquer(r) || r.motivo.includes(motivo)) && vale(r, pedido)).map(r => r.id);
const iguais = (a, b) => a.length === b.length && a.every(x => b.includes(x));
const paraOAgente = id => ({ id, texto: REGRA[id].texto, decisoes_permitidas: REGRA[id].decisao });
function soAsQueValem(ids, pedido) {
  const gerais = D.REGRAS.filter(r => qualquer(r) && vale(r, pedido)).map(r => r.id); // cancelado ou já reembolsado
  return semRepetir([...ids.filter(i => vale(REGRA[i], pedido)), ...gerais]).map(paraOAgente);
}
function carta(p, pedido) {
  if (p.decisao === "pedir_informacao") return D.PEDIR[p.regra] ?? null;
  const texto = D.CARTAS[`${p.regra} ${p.decisao}`];
  if (!texto || !pedido) return null;
  const campos = { produto: pedido.produto, numero: pedido.numero, valor: reais(p.valor), dias: dias(pedido.dias_desde_a_entrega), atraso: dias(pedido.dias_de_atraso), falta: pedido.item_que_falta, reembolso: pedido.dinheiro_devolvido_em };
  return texto.replace(/\{(\w+)\}/g, (_, c) => campos[c]);
}

// ---------- as fichas ----------
const resolver = (s, raiz) => s.$ref ? raiz.$defs[s.$ref.split("/").pop()] : s;
/** Confere a entrega com a ficha. Devolve [valor, erro]. */
export function conferirFicha(v, s, raiz = s, onde = "ficha") {
  s = resolver(s, raiz);
  if (s.anyOf) {
    if (v == null || (typeof v === "string" && /^\s*null\s*$/i.test(v))) return [null, null]; // o modelo às vezes escreve a palavra "null"
    return conferirFicha(v, s.anyOf.find(o => o.type !== "null"), raiz, onde);
  }
  const ruim = m => [v, `${onde}: ${m}`];
  if (s.type === "object") {
    if (!v || typeof v !== "object" || Array.isArray(v)) return ruim("precisa ser um objeto");
    const novo = {};
    for (const [campo, regra] of Object.entries(s.properties)) {
      if (!Object.hasOwn(v, campo)) return ruim(`faltou o campo ${campo}`);
      const [x, erro] = conferirFicha(v[campo], regra, raiz, campo); if (erro) return [v, erro];
      novo[campo] = x;
    }
    return [novo, null];
  }
  if (s.type === "array") {
    if (!Array.isArray(v)) return ruim("precisa ser uma lista");
    if (v.length < (s.minItems ?? 0) || v.length > (s.maxItems ?? Infinity)) return ruim(`precisa ter de ${s.minItems ?? 0} a ${s.maxItems} itens`);
    const novos = [];
    for (const x of v) { const [n, erro] = conferirFicha(x, s.items, raiz, onde); if (erro) return [v, erro]; novos.push(n) }
    return [novos, null];
  }
  if (s.type === "integer" || s.type === "number") {
    const n = typeof v === "string" && v.trim() ? Number(v) : v;
    if (typeof n !== "number" || !Number.isFinite(n) || (s.type === "integer" && !Number.isInteger(n))) return ruim("precisa ser um número");
    return n < (s.minimum ?? -Infinity) ? ruim(`precisa ser pelo menos ${s.minimum}`) : [n, null];
  }
  if (typeof v !== "string") return ruim("precisa ser um texto");
  if (s.const !== undefined ? v !== s.const : s.enum && !s.enum.includes(v)) return ruim(`precisa ser um destes: ${(s.enum ?? [s.const]).join(", ")}`);
  if ([...v].length > (s.maxLength ?? Infinity)) return ruim(`passou de ${s.maxLength} letras`);
  return [v, null];
}

// ---------- o que cada agente fez, em uma frase: o mesmo que tela/gerar.py ----------
function contar(agente, f, pedido) {
  if (agente === "coordenador") return `Entendeu: ${D.NA_TELA.motivo[f.motivo]}, ${f.numero_pedido ? `pedido ${f.numero_pedido}` : "sem número de pedido"}.`;
  if (agente === "pedidos") return f.fatos_importantes;
  if (agente === "politicas") {
    const fora = f.regras.filter(r => pedido && !vale(REGRA[r], pedido));
    return `Separou ${f.regras.join(", ")}.` + (fora.length ? ` O código descartou ${fora.join(", ")} pelos números.` : "");
  }
  if (agente === "atendente") return `Propôs ${D.NA_TELA.decisao[f.decisao] ?? f.decisao}${f.valor ? " " + reais(f.valor) : ""}, pela regra ${f.regra}.`;
  if (agente === "desempate") return `Desempatou: ${f.por_que}`;
  return `Releu a mensagem: ${f.problema}`;
}

// ---------- a equipe ----------
const LETRA = "[\\p{L}\\p{N}_]", BORDA = `(?:(?<=${LETRA})(?!${LETRA})|(?<!${LETRA})(?=${LETRA}))`; // o \b do JavaScript não conhece acentos
const ESCRITO = new RegExp(`${BORDA}(?:ped|pedido|n[ºo°])${BORDA}\\D{0,5}(\\d{3,})`, "iu");
const soLetras = t => (t.toLowerCase().match(/[\p{L}\p{N}_]+/gu) ?? []).join(" ");
const semRepetir = l => [...new Set(l)];

/** Resolve uma reclamação. avisar({passos, andando}) é chamada a cada mudança, para a tela acompanhar. */
export async function atender(mensagem, gerar, avisar = () => {}, relogio = () => performance.now()) {
  const passos = [], andando = [];
  let chamadas = 0, pedido = null, triagem, fatos, regras, proposta, motivoDevolucao = null, devolucoes = 0, revisto = false, encaminhar = null;
  const falhas = [];
  const mostrar = () => avisar({ passos: structuredClone(passos), andando: [...andando] });

  async function pedir(agente, dados, ficha = D.FICHAS[agente], conferir) {
    const naTela = agente === "desempate" ? "coordenador" : agente;
    let erro = null;
    for (let tentativa = 1; tentativa <= TENTATIVAS; tentativa++) {
      if (++chamadas > MAX_CHAMADAS) throw new FalhaAgente("a equipe passou do limite de consultas ao modelo");
      const texto = erro === null ? dados : `${dados}\n\nSua entrega anterior foi recusada: ${erro}\nCorrija.`;
      const inicio = relogio(); let f;
      andando.push(naTela); mostrar();
      try {
        const bruto = await gerar(D.INSTRUCOES[agente], texto, ficha, agente);
        let lido; try { lido = JSON.parse(bruto) } catch { lido = undefined }
        [f, erro] = lido === undefined ? [null, "fora do formato: não é JSON"] : conferirFicha(lido, ficha);
        if (erro && lido !== undefined) erro = "fora do formato: " + erro;
        erro ??= conferir?.(f) ?? null;
      } catch (e) {
        if (e instanceof SemCota) throw e;
        erro = `o modelo não respondeu (${e.name})`;
      } finally { andando.splice(andando.indexOf(naTela), 1) }
      anotar(agente, f, erro, Math.round((relogio() - inicio) / 100) / 10);
      if (erro === null) return f;
    }
    throw new FalhaAgente(`${agente} falhou ${TENTATIVAS} vezes. Último erro: ${erro}`);
  }
  function anotar(agente, f, erro, segundos) {
    if (agente === "desempate") { // o coordenador responde duas vezes, com a ordem trocada: na tela, um passo só
      if (erro) return;
      const ultimo = passos.at(-1);
      if (ultimo.desempate) ultimo.segundos += segundos;
      else { ultimo.devolveu = true; passos.push({ agente: "coordenador", desempate: true, segundos, texto: contar(agente, f) }) }
    } else {
      if (agente === "supervisor") aprovado();
      passos.push({ agente, segundos, texto: erro ? `Entrega recusada: ${erro}` : contar(agente, f, pedido), ...(erro && { erro: true }) });
    }
    mostrar();
  }
  const aprovado = () => { if (passos.at(-1).agente === "atendente") passos.push({ agente: "checagem", texto: "Regra, decisão e valor combinam." }) };

  async function triar() {
    const conferir = f => {
      const numeros = mensagem.match(/\d+/g) ?? [], escrito = mensagem.match(ESCRITO);
      if (f.numero_pedido !== null && !numeros.includes(String(f.numero_pedido))) return `${f.numero_pedido} não está na mensagem do cliente. Os números que ele escreveu são: ${numeros.join(", ") || "nenhum; use null"}`;
      if (f.numero_pedido === null && escrito) return `o cliente escreveu o número do pedido: ${escrito[1]}`;
      return null;
    };
    let f = await pedir("coordenador", montarTexto({ mensagem }), undefined, conferir);
    const p = consultarPedido(f.numero_pedido);
    if (p && !regrasDoMotivo(f.motivo, p).length) {
      const ficha = structuredClone(D.FICHAS.coordenador);
      ficha.properties.motivo.enum = Object.keys(D.SIGNIFICADO).filter(m => regrasDoMotivo(m, p).length);
      f = await pedir("coordenador", montarTexto({ mensagem, sistema: `A situação do pedido é ${p.situacao}. O motivo ${f.motivo} não combina com ela.` }), ficha, conferir);
    }
    return f;
  }
  const lerPedido = async () => { fatos = await pedir("pedidos", `mensagem:\n${mensagem}\n\nsistema:\n${D.PEDIDOS[pedido.numero]}`) };
  async function escolherRegras() {
    const achadas = D.BUSCA[triagem.motivo], lista = achadas.map(id => ({ id, texto: REGRA[id].texto }));
    const f = await pedir("politicas", montarTexto({ motivo: triagem.motivo, reclamacao: triagem.resumo, regras: lista }), undefined,
      f => { const fora = f.regras.find(r => !achadas.includes(r)); return fora ? `a regra ${fora} não está na lista` : null });
    regras = soAsQueValem(semRepetir(f.regras), pedido);
    if (!regras.length) falhas.push("nenhuma das regras escolhidas vale para os números deste pedido");
  }
  async function decidir() {
    const { motivo_da_decisao, ...anterior } = proposta ?? {};
    const partes = { mensagem, motivo: D.NOME[triagem.motivo], desejo: triagem.desejo, sistema: D.PEDIDOS[pedido.numero], fatos, regras, proposta_anterior: proposta ? anterior : null, motivo_da_devolucao: motivoDevolucao };
    proposta = await pedir("atendente", montarTexto(partes));
  }
  function checar() {
    const r = REGRA[proposta.regra];
    if (!r) return `A regra ${proposta.regra} não existe.`;
    if (!vale(r, pedido)) return `A regra ${r.id} não vale para este pedido, pelos números do sistema.`;
    if (!r.decisao.includes(proposta.decisao)) return `A regra ${r.id} não permite ${proposta.decisao}. Com ela, a decisão só pode ser: ${r.decisao.join(" ou ")}. Corrija o campo decisao.`;
    if (proposta.decisao !== "reembolsar" && proposta.valor !== 0) return "Só reembolso pode ter valor maior que zero.";
    if (proposta.decisao === "reembolsar" && proposta.valor !== pedido[r.valor]) return `Pela regra ${r.id}, o valor devolvido é o ${r.valor.replaceAll("_", " ")}: ${escrever(pedido[r.valor], "valor")}.`;
    return null;
  }
  function devolver(motivo) {
    if (devolucoes === D.MAX_DEVOLUCOES) encaminhar = `limite de devoluções atingido: ${motivo}`;
    else { devolucoes++; motivoDevolucao = motivo }
  }
  function contarProblemas(f) {
    const texto = soLetras(mensagem), provados = f.achados.filter(a => soLetras(a.trecho) && texto.includes(soLetras(a.trecho)));
    let vistos = semRepetir(provados.map(a => D.CAUSA[a.causa]));
    const comprou = f.comprou.trim().toLowerCase(), recebeu = f.recebeu.trim().toLowerCase();
    if (["", "nada"].includes(recebeu) || recebeu.startsWith(comprou)) vistos = vistos.filter(m => m !== "produto_errado");
    if (vistos.includes("dano_do_cliente")) return ["dano_do_cliente", D.SIGNIFICADO.dano_do_cliente];
    vistos = vistos.map(m => m === "reembolso_pendente" ? "arrependimento" : m).filter(m => regrasDoMotivo(m, pedido).length);
    const daLoja = new Map(); // o mesmo conjunto de regras conta uma vez só; fica o último motivo, como no Python
    for (const m of vistos) if (D.DA_LOJA.includes(m)) daLoja.set(regrasDoMotivo(m, pedido).sort().join(), m);
    const motivos = [...daLoja.values()];
    if (motivos.length > 1) return ["varios_problemas", "a loja errou em duas coisas diferentes: " + motivos.map(m => D.NOME[m]).join(" e também ") + "."];
    const motivo = motivos[0] ?? vistos[0] ?? null;
    return [motivo, D.SIGNIFICADO[motivo]];
  }
  async function desempatar(um, outro, significa) {
    const votos = [], texto = { [um]: D.SIGNIFICADO[um], [outro]: significa };
    for (const [a, b] of [[um, outro], [outro, um]]) {
      const f = await pedir("desempate", montarTexto({ mensagem, leitura_A: `${a}: ${texto[a]}`, leitura_B: `${b}: ${texto[b]}` }));
      votos.push(f.leitura === "A" ? a : b);
    }
    if (votos[0] === votos[1]) return votos[0];
    if (votos.includes("varios_problemas")) return "varios_problemas";
    if (votos.includes("nao_esta_claro")) { const concreto = um === "nao_esta_claro" ? outro : um; return D.DA_LOJA.includes(concreto) || concreto === um ? concreto : null }
    return D.DA_LOJA.includes(um) && outro === "arrependimento" ? um : null;
  }
  async function supervisionar() {
    const r = REGRA[proposta.regra], motivo = qualquer(r) || r.motivo.includes(triagem.motivo) ? triagem.motivo : r.motivo[0];
    const valem = regrasDoMotivo(motivo, pedido);
    motivoDevolucao = null; revisto = true;
    if (valem.length && valem.every(i => qualquer(REGRA[i]))) return;
    aprovado();
    const f = await pedir("supervisor", montarTexto({ mensagem }));
    const [lido, significa] = contarProblemas(f);
    if (lido === null || lido === motivo || iguais(regrasDoMotivo(lido, pedido), valem)) return;
    const final = await desempatar(motivo, lido, significa);
    if (final === motivo) return;
    const porQue = `O motivo parece ser ${D.NOME[lido]}, e não ${D.NOME[motivo]}. ${f.problema}`;
    if (final === null) { encaminhar = `O coordenador e o supervisor não chegaram a um acordo. ${porQue}`; return }
    devolver(porQue);
    Object.assign(passos.findLast(p => p.agente === "supervisor"), { devolveu: true, texto: porQue });
    if (!encaminhar) { triagem = { ...triagem, motivo: final }; proposta = null }
  }

  async function trabalhar() {
    triagem = await triar();
    pedido = consultarPedido(triagem.numero_pedido);
    if (!pedido) { proposta = { decisao: "pedir_informacao", valor: 0, regra: triagem.numero_pedido === null ? "R0" : "R16" }; return }
    for (;;) {
      const prontos = await Promise.allSettled([lerPedido(), escolherRegras()]);
      for (const p of prontos) if (p.status === "rejected") throw p.reason;
      for (;;) {
        if (falhas.length) return;
        await decidir();
        const erro = checar();
        if (!erro) { motivoDevolucao = null; break }
        devolver(erro); passos.push({ agente: "checagem", devolveu: true, texto: erro }); mostrar();
        if (encaminhar) return;
      }
      if (revisto || D.SEM_CONFERENCIA.includes(proposta.regra)) return;
      await supervisionar();
      if (encaminhar || proposta) return;
    }
  }
  try { await trabalhar() } catch (e) { if (!(e instanceof FalhaAgente)) throw e; falhas.push(e.message) }

  const escrita = proposta ? carta(proposta, pedido) : null, r = proposta && REGRA[proposta.regra];
  const motivo = falhas.length ? falhas.join("; ") : encaminhar ? encaminhar
    : proposta.valor > D.LIMITE ? `valor acima de R$ ${D.LIMITE}`
    : proposta.decisao === "encaminhar" && r.decisao.includes("encaminhar") ? `regra ${r.id}: ${r.texto}`
    : escrita === null ? `não existe carta para ${proposta.decisao} com a regra ${proposta.regra}` : null;
  if (passos.at(-1)?.agente === "atendente" && !passos.at(-1).erro) aprovado();
  passos.push({ agente: "final", destino: motivo ? "pessoa" : "resposta", motivo, carta: motivo ? D.PARA_PESSOA : escrita });
  mostrar();
  return { proposta, pedido: pedido?.numero ?? null, destino: motivo ? "pessoa" : "resposta", encaminhar: motivo, carta: motivo ? D.PARA_PESSOA : escrita, devolucoes, falhas, passos, chamadas };
}
