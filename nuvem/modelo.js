// O único arquivo que conhece o modelo da nuvem.
export const MODELO = "@cf/google/gemma-4-26b-a4b-it";
// "Neurônio" é a unidade de cobrança da Cloudflare. O plano grátis dá 10 mil por dia. Preço por token, lido em 2026-12-28:
// https://developers.cloudflare.com/workers-ai/platform/pricing/
const LIDO = 9091 / 1e6, ESCRITO = 27273 / 1e6;

const semTitulos = s => Array.isArray(s) ? s.map(semTitulos) : s && typeof s === "object"
  ? Object.fromEntries(Object.entries(s).filter(([k, v]) => !((k === "title" || k === "description") && typeof v === "string")).map(([k, v]) => [k, semTitulos(v)])) : s;

export function pergunta(instrucao, texto, ficha) {
  const schema = semTitulos(ficha);
  return {
    // o formato vai também por escrito, porque a Cloudflare não garante que o modelo o siga
    messages: [{ role: "system", content: `${instrucao}\n\nResponda só com um JSON neste formato, sem mais nada:\n${JSON.stringify(schema)}` }, { role: "user", content: texto }],
    temperature: 0, seed: 1, max_completion_tokens: 900, chat_template_kwargs: { enable_thinking: false },
    response_format: { type: "json_schema", json_schema: { name: "ficha", schema } },
  };
}
export function resposta(r) {
  const bruto = r?.choices?.[0]?.message?.content ?? r?.response ?? "", uso = r?.usage ?? {};
  const texto = typeof bruto === "string" ? bruto.match(/\{[\s\S]*\}/)?.[0] ?? bruto : JSON.stringify(bruto); // às vezes o JSON vem entre crases
  const lidos = uso.prompt_tokens ?? 0, escritos = uso.completion_tokens ?? 0;
  return { texto, lidos, escritos, neuronios: lidos * LIDO + escritos * ESCRITO };
}
/** A cota diária grátis acabou (erro 3036). O 3040 é só a fila cheia, e vale tentar de novo. */
export const cotaAcabou = e => /3036|daily free allocation/i.test(`${e?.code ?? ""} ${e?.message ?? e}`);
