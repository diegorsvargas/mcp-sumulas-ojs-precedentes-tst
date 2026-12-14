// Testes do conector: simula o Claude chamando o servidor, usando a base local.
// Rodar: node mcp/test/teste.mjs
import { readFileSync } from "node:fs";
import assert from "node:assert/strict";
import worker, { preparar } from "../src/index.js";

const bruto = readFileSync(new URL("../../sumulas/data/base.json", import.meta.url), "utf8");
const base = preparar(JSON.parse(bruto));
const env = { __dados: base };
let id = 0;

async function rpc(method, params, esperaCorpo = true) {
  const msg = { jsonrpc: "2.0", method, ...(params ? { params } : {}), ...(esperaCorpo ? { id: ++id } : {}) };
  const resp = await worker.fetch(new Request("https://exemplo.workers.dev/mcp", {
    method: "POST",
    headers: { "Content-Type": "application/json", Accept: "application/json, text/event-stream" },
    body: JSON.stringify(msg),
  }), env);
  return { status: resp.status, corpo: resp.status === 202 ? null : await resp.json() };
}
const chamar = async (name, args) => (await rpc("tools/call", { name, arguments: args })).corpo.result;
let ok = 0;
const teste = async (nome, fn) => { await fn(); ok++; console.log("ok -", nome); };

await teste("initialize negocia versão e informa ferramentas", async () => {
  const { corpo } = await rpc("initialize", { protocolVersion: "2025-06-18", capabilities: {}, clientInfo: { name: "teste", version: "1" } });
  assert.equal(corpo.result.protocolVersion, "2025-06-18");
  assert.ok(corpo.result.capabilities.tools);
  assert.equal(corpo.result.serverInfo.name, "sumulas-trabalhistas");
});
await teste("notificação recebe 202 sem corpo", async () => {
  const r = await rpc("notifications/initialized", null, false);
  assert.equal(r.status, 202);
});
await teste("tools/list traz as 3 ferramentas", async () => {
  const { corpo } = await rpc("tools/list", {});
  assert.deepEqual(corpo.result.tools.map((t) => t.name), ["buscar_por_numero", "buscar_por_palavras", "ler_historico"]);
});
await teste("Súmula 331 do TST pelo número", async () => {
  const r = await chamar("buscar_por_numero", { numero: 331, fonte: "sumula-tst" });
  const t = r.content[0].text;
  assert.match(t, /Súmula nº 331 do TST \(Vigente\)/);
  assert.match(t, /CONTRATO DE PRESTAÇÃO DE SERVIÇOS/);
  assert.match(t, /slimlegaltech\.me\/sumulas\/#tst-sum-331/);
});
await teste("número sem fonte encontra várias fontes", async () => {
  const t = (await chamar("buscar_por_numero", { numero: 5 })).content[0].text;
  assert.match(t, /Súmula nº 5 do TST/);
  assert.match(t, /Precedente Normativo nº 5/);
});
await teste("OJ 394 da SBDI-I", async () => {
  const t = (await chamar("buscar_por_numero", { numero: 394, fonte: "oj-sbdi-1" })).content[0].text;
  assert.match(t, /REPOUSO SEMANAL REMUNERADO/);
});
await teste("palavras sem acento: terceirizacao", async () => {
  const t = (await chamar("buscar_por_palavras", { consulta: "terceirizacao", situacao: "todas" })).content[0].text;
  assert.match(t, /OJ-SDI1-383/);
});
await teste("trecho exato e exclusão", async () => {
  const t = (await chamar("buscar_por_palavras", { consulta: "\"dano moral\"", fontes: ["sumula-trt4"] })).content[0].text;
  assert.match(t, /resultado\(s\)/);
  assert.match(t, /dano moral/i);
  // A exclusão com hífen precisa tirar os enunciados que têm a palavra.
  const com = (await chamar("buscar_por_palavras", { consulta: "horas extras", limite: 30 })).content[0].text;
  assert.match(com, /BANCÁRIO/);
  const sem = (await chamar("buscar_por_palavras", { consulta: "horas extras -bancario", limite: 30 })).content[0].text;
  assert.doesNotMatch(sem, /bancári/i); // (a consulta ecoada no topo traz "bancario" sem acento)
});
await teste("limite de resultados com texto completo", async () => {
  const t = (await chamar("buscar_por_palavras", { consulta: "horas extras", limite: 3 })).content[0].text;
  assert.equal((t.match(/^## /gm) || []).length, 3);
  assert.match(t, /Outros resultados/);
});
await teste("histórico da Súmula 6", async () => {
  const t = (await chamar("ler_historico", { numero: 6, fonte: "sumula-tst" })).content[0].text;
  assert.match(t, /Redação original/);
});
await teste("erros claros para entrada inválida", async () => {
  const r = await chamar("buscar_por_numero", { numero: 1, fonte: "stj" });
  assert.equal(r.isError, true);
  const { corpo } = await rpc("tools/call", { name: "nao_existe", arguments: {} });
  assert.equal(corpo.error.code, -32602);
});
await teste("GET em /mcp responde 405 e / explica o endereço", async () => {
  assert.equal((await worker.fetch(new Request("https://x.dev/mcp"), env)).status, 405);
  assert.match(await (await worker.fetch(new Request("https://x.dev/"), env)).text(), /x\.dev\/mcp/);
});
await teste("carrega a base do site pela internet", async () => {
  globalThis.fetch = async () => new Response(bruto, { status: 200 });
  const r = await worker.fetch(new Request("https://x.dev/mcp", {
    method: "POST",
    body: JSON.stringify({ jsonrpc: "2.0", id: 99, method: "tools/call", params: { name: "buscar_por_numero", arguments: { numero: 331, fonte: "sumula-tst" } } }),
  }), {});
  assert.match((await r.json()).result.content[0].text, /Súmula nº 331 do TST/);
});
await teste("site fora do ar: usa a última versão boa", async () => {
  const agora = Date.now;
  Date.now = () => agora() + 3 * 60 * 60 * 1000; // passa 3 horas: memória vencida
  globalThis.fetch = async () => { throw new Error("sem conexão"); };
  try {
    const r = await worker.fetch(new Request("https://x.dev/mcp", {
      method: "POST",
      body: JSON.stringify({ jsonrpc: "2.0", id: 100, method: "tools/call", params: { name: "buscar_por_numero", arguments: { numero: 331, fonte: "sumula-tst" } } }),
    }), {});
    const res = (await r.json()).result;
    assert.notEqual(res.isError, true);
    assert.match(res.content[0].text, /Súmula nº 331 do TST/);
  } finally {
    Date.now = agora;
  }
});
console.log(`\n${ok} testes passaram.`);
