// Abre o jogo completo no computador, sem Cloudflare e sem gastar cota: quem responde é o qwen3:4b, pelo Ollama.
//   node nuvem/local.mjs    e abra http://127.0.0.1:8790
import { createServer } from "node:http";
import { readFile } from "node:fs/promises";
import { Readable } from "node:stream";
import worker, { Cota } from "./worker.js";

const PORTA = 8790, gaveta = new Map();
const contador = new Cota({ storage: { get: async k => structuredClone(gaveta.get(k)), put: async (k, v) => gaveta.set(k, structuredClone(v)) } });
async function ollama(_, p) {
  const r = await fetch("http://127.0.0.1:11434/api/chat", { method: "POST", body: JSON.stringify({ model: "qwen3:4b", stream: false, think: false, messages: p.messages, format: p.response_format.json_schema.schema, options: { temperature: 0, seed: 1, num_ctx: 4096, num_predict: 900 } }) });
  if (!r.ok) throw new Error(`Ollama: ${r.status}`);
  const d = await r.json();
  return { choices: [{ message: d.message }], usage: { prompt_tokens: d.prompt_eval_count, completion_tokens: d.eval_count } };
}
export const ambiente = {
  AI: { run: ollama },
  COTA: { idFromName: n => n, get: () => ({ fetch: (u, o) => contador.fetch(new Request(u, o)) }) },
  ASSETS: { fetch: async r => new URL(r.url).pathname === "/" ? new Response(await readFile(new URL("../jogo/index.html", import.meta.url)), { headers: { "Content-Type": "text/html; charset=utf-8", ...await cabecalhos() } }) : new Response("Página não encontrada.", { status: 404 }) },
};
const cabecalhos = async () => Object.fromEntries((await readFile(new URL("../jogo/_headers", import.meta.url), "utf8")).trim().split("\n").slice(1).map(l => l.trim().split(/: (.*)/s).slice(0, 2)));

if (process.argv[1]?.endsWith("local.mjs")) createServer(async (req, res) => {
  const corpo = req.method === "POST" ? Readable.toWeb(req) : undefined;
  const r = await worker.fetch(new Request(`http://${req.headers.host}${req.url}`, { method: req.method, headers: req.headers, body: corpo, duplex: "half" }), ambiente, { waitUntil() {} });
  res.writeHead(r.status, Object.fromEntries(r.headers));
  if (r.body) Readable.fromWeb(r.body).on("error", () => {}).pipe(res); else res.end();
}).listen(PORTA, "127.0.0.1", () => console.log(`O jogo está aberto em http://127.0.0.1:${PORTA}\nPara fechar, aperte Ctrl + C.`));
