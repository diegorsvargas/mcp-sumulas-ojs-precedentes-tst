// Conector MCP do Banco de Súmulas Trabalhistas.
//
// Servidor MCP "streamable HTTP" sem estado, para Cloudflare Workers (plano
// gratuito). Não usa bibliotecas externas: responde JSON-RPC em POST /mcp.
// Os dados vêm da mesma base publicada pelo site (DATA_URL), então atualizar
// o site atualiza o conector.

const VERSOES_PROTOCOLO = ["2025-06-18", "2025-03-26", "2024-11-05"];
const SERVIDOR = { name: "sumulas-trabalhistas", title: "Súmulas Trabalhistas (TST e TRT4)", version: "1.0.0" };
const DATA_URL_PADRAO = "https://slimlegaltech.me/sumulas/data/base.json";
const SITE_PADRAO = "https://slimlegaltech.me/sumulas/";
const CACHE_MS = 60 * 60 * 1000; // recarrega a base no máximo a cada 1 hora (+ até 1 hora de cache da Cloudflare)

const FONTES = {
  "sumula-tst": "Súmula TST",
  "oj-sbdi-1": "OJ SBDI-I",
  "oj-sbdi-2": "OJ SBDI-II",
  "oj-sbdi-1-transitoria": "OJ SBDI-I Transitória",
  "oj-sdc": "OJ SDC",
  "oj-tp-oe": "OJ TP/OE",
  "pn": "PN",
  "sumula-trt4": "Súmula TRT4",
};
const ORDEM = Object.values(FONTES);

const INSTRUCOES =
  "Base oficial de Súmulas, Orientações Jurisprudenciais e Precedentes Normativos do TST e de Súmulas do TRT da 4ª Região. " +
  "Use buscar_por_numero quando o usuário citar um número (ex.: Súmula 331, OJ 394 da SBDI-I, PN 5). " +
  "Use buscar_por_palavras para temas. Cite o texto exatamente como retornado e informe se o enunciado está cancelado. " +
  "Os textos foram extraídos automaticamente dos documentos oficiais: recomende conferir no site do tribunal antes de citar em peças.";

const FERRAMENTAS = [
  {
    name: "buscar_por_numero",
    title: "Buscar enunciado pelo número",
    description:
      "Devolve o texto integral de um enunciado pelo número. Sem 'fonte', procura o número em todas as fontes " +
      "(Súmulas TST, OJs, Precedentes Normativos e Súmulas TRT4). Inclui vigentes e cancelados.",
    inputSchema: {
      type: "object",
      properties: {
        numero: { type: "integer", minimum: 1, description: "Número do enunciado. Ex.: 331" },
        fonte: { type: "string", enum: Object.keys(FONTES), description: "Opcional. Restringe a busca a uma fonte." },
      },
      required: ["numero"],
      additionalProperties: false,
    },
    annotations: { readOnlyHint: true, openWorldHint: false },
  },
  {
    name: "buscar_por_palavras",
    title: "Buscar enunciados por palavras",
    description:
      "Procura enunciados que contenham TODAS as palavras informadas, sem diferenciar acentos nem maiúsculas. " +
      "Aceita trecho exato entre aspas (\"dano moral\"), exclusão com hífen (-cancelada) e parte de palavra (terceiriz). " +
      "Resultados ordenados por relevância.",
    inputSchema: {
      type: "object",
      properties: {
        consulta: { type: "string", minLength: 1, description: "Palavras ou trecho. Ex.: horas extras bancário" },
        fontes: { type: "array", items: { type: "string", enum: Object.keys(FONTES) }, description: "Opcional. Limita às fontes indicadas." },
        situacao: { type: "string", enum: ["vigentes", "canceladas", "todas"], description: "Padrão: vigentes." },
        incluir_historico: { type: "boolean", description: "Procura também nas redações antigas. Padrão: false." },
        limite: { type: "integer", minimum: 1, maximum: 30, description: "Máximo de resultados com texto completo. Padrão: 10." },
      },
      required: ["consulta"],
      additionalProperties: false,
    },
    annotations: { readOnlyHint: true, openWorldHint: false },
  },
  {
    name: "ler_historico",
    title: "Ler histórico de redação",
    description: "Devolve o histórico de redação (alterações, resoluções e redações anteriores) de um enunciado.",
    inputSchema: {
      type: "object",
      properties: {
        numero: { type: "integer", minimum: 1 },
        fonte: { type: "string", enum: Object.keys(FONTES), description: "Fonte do enunciado." },
      },
      required: ["numero", "fonte"],
      additionalProperties: false,
    },
    annotations: { readOnlyHint: true, openWorldHint: false },
  },
];

// ---------------------------------------------------------------- dados

let cache = { dados: null, em: 0 };

export function norm(s) {
  return String(s || "").toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "");
}

export function preparar(base) {
  for (const r of base) {
    r._t = norm(r.sigla + " " + r.titulo);
    r._e = norm([r.situacao, r.publicacao, ...r.enunciado].join(" "));
    r._h = norm(r.historico.map((h) => h.texto).join(" "));
  }
  return base;
}

async function carregar(env) {
  if (env.__dados) return env.__dados; // usado nos testes
  if (cache.dados && Date.now() - cache.em < CACHE_MS) return cache.dados;
  const url = env.DATA_URL || DATA_URL_PADRAO;
  try {
    const resp = await fetch(url, { cf: { cacheTtl: 3600, cacheEverything: true } });
    if (!resp.ok) throw new Error(`Não foi possível carregar a base (${resp.status}).`);
    cache = { dados: preparar(await resp.json()), em: Date.now() };
  } catch (e) {
    // Site fora do ar, rede instável ou arquivo corrompido: usa a última versão boa.
    if (cache.dados) return cache.dados;
    throw e;
  }
  return cache.dados;
}

// ---------------------------------------------------------------- busca

function contar(hay, t) {
  let c = 0;
  for (let i = hay.indexOf(t); i !== -1; i = hay.indexOf(t, i + t.length)) c++;
  return c;
}

export function interpretarConsulta(q) {
  const frases = [];
  const resto = norm(q).replace(/"([^"]+)"/g, (_, f) => {
    if (f.trim()) frases.push(f.trim());
    return " ";
  });
  const termos = [];
  const excl = [];
  for (const t of resto.split(/\s+/).filter(Boolean)) {
    if (t[0] === "-" && t.length > 1) excl.push(t.slice(1));
    else termos.push(t);
  }
  return { termos: termos.concat(frases), excl };
}

export function buscarPalavras(base, { consulta, fontes, situacao = "vigentes", incluir_historico = false }) {
  const { termos, excl } = interpretarConsulta(consulta);
  if (!termos.length) return [];
  const rotulos = fontes && fontes.length ? fontes.map((f) => FONTES[f]) : ORDEM;
  const st = situacao === "canceladas" ? "Cancelada" : situacao === "todas" ? null : "Vigente";
  const frase = termos.join(" ");
  const res = [];
  for (const r of base) {
    if (!rotulos.includes(r.rotulo) || (st && r.status !== st)) continue;
    const tudo = r._t + " " + r._e + (incluir_historico ? " " + r._h : "");
    if (excl.some((x) => tudo.includes(x))) continue;
    let score = 0;
    let ok = true;
    for (const t of termos) {
      if (!tudo.includes(t)) { ok = false; break; }
      score += contar(r._t, t) * 6 + contar(r._e, t) * 2 + (incluir_historico ? contar(r._h, t) * 0.5 : 0);
    }
    if (!ok) continue;
    if (frase.includes(" ")) score += contar(r._t, frase) * 12 + contar(r._e, frase) * 6;
    res.push({ r, score });
  }
  res.sort((a, b) => b.score - a.score || ORDEM.indexOf(a.r.rotulo) - ORDEM.indexOf(b.r.rotulo) || a.r.numero - b.r.numero);
  return res.map((x) => x.r);
}

export function buscarNumero(base, numero, fonte) {
  const rot = fonte ? FONTES[fonte] : null;
  return base
    .filter((r) => r.numero === numero && (!rot || r.rotulo === rot))
    .sort((a, b) => ORDEM.indexOf(a.rotulo) - ORDEM.indexOf(b.rotulo));
}

// ---------------------------------------------------------------- formatação

function nomeLongo(r) {
  switch (r.rotulo) {
    case "Súmula TST": return `Súmula nº ${r.numero} do TST`;
    case "Súmula TRT4": return `Súmula nº ${r.numero} do TRT da 4ª Região`;
    case "PN": return `Precedente Normativo nº ${r.numero} da SDC do TST`;
    case "OJ TP/OE": return `Orientação Jurisprudencial nº ${r.numero} do Tribunal Pleno/Órgão Especial do TST`;
    default: return `Orientação Jurisprudencial nº ${r.numero} da ${r.orgao} do TST`;
  }
}

function formatar(r, site, completo = true) {
  const situacao = r.status === "Cancelada" ? "CANCELADA" : "Vigente";
  const linhas = [`## ${nomeLongo(r)} (${situacao})`, `**${r.titulo}**`];
  const sit = [r.situacao, r.publicacao].filter(Boolean).join(" — ");
  if (sit) linhas.push(`Situação/publicação: ${sit}`);
  const texto = r.enunciado.length ? r.enunciado : ["(O livro oficial não traz o texto deste enunciado; veja o histórico.)"];
  linhas.push("", completo ? texto.join("\n\n") : texto.join(" ").slice(0, 400) + (texto.join(" ").length > 400 ? "…" : ""));
  linhas.push("", `Cabeçalho oficial: ${r.cabecalho}`, `Link: ${site}#${r.id}`);
  if (r.historico.length) linhas.push(`Histórico de redação: ${r.historico.length} registro(s) — use ler_historico para ver.`);
  return linhas.join("\n");
}

function texto(t, erro = false) {
  return { content: [{ type: "text", text: t }], ...(erro ? { isError: true } : {}) };
}

// ---------------------------------------------------------------- ferramentas

async function chamarFerramenta(nome, args, env) {
  const base = await carregar(env);
  const site = env.SITE_URL || SITE_PADRAO;
  args = args || {};

  if (nome === "buscar_por_numero") {
    const n = Number(args.numero);
    if (!Number.isInteger(n) || n < 1) return texto("Informe um número inteiro positivo em 'numero'.", true);
    if (args.fonte && !FONTES[args.fonte]) return texto(`Fonte inválida. Use uma destas: ${Object.keys(FONTES).join(", ")}.`, true);
    const res = buscarNumero(base, n, args.fonte);
    if (!res.length) return texto(`Nenhum enunciado nº ${n}${args.fonte ? ` em ${FONTES[args.fonte]}` : ""}.`);
    return texto(`${res.length} enunciado(s) com o nº ${n}:\n\n` + res.map((r) => formatar(r, site)).join("\n\n---\n\n"));
  }

  if (nome === "buscar_por_palavras") {
    if (!args.consulta || !String(args.consulta).trim()) return texto("Informe as palavras em 'consulta'.", true);
    const invalidas = (args.fontes || []).filter((f) => !FONTES[f]);
    if (invalidas.length) return texto(`Fonte inválida: ${invalidas.join(", ")}.`, true);
    const limite = Math.min(Math.max(parseInt(args.limite ?? 10, 10) || 10, 1), 30);
    const res = buscarPalavras(base, args);
    if (!res.length) {
      return texto(`Nada encontrado para "${args.consulta}". Tente menos palavras, parte da palavra (ex.: terceiriz) ou situacao="todas".`);
    }
    const completos = res.slice(0, limite).map((r) => formatar(r, site));
    const resto = res.slice(limite, limite + 40).map((r) => `- ${r.sigla} — ${r.titulo}${r.status === "Cancelada" ? " (cancelada)" : ""}`);
    let out = `${res.length} resultado(s) para "${args.consulta}". Mostrando ${completos.length} com texto completo:\n\n` + completos.join("\n\n---\n\n");
    if (resto.length) out += `\n\n---\n\nOutros resultados (use buscar_por_numero para ler):\n${resto.join("\n")}`;
    if (res.length > limite + 40) out += `\n… e mais ${res.length - limite - 40}. Refine a consulta.`;
    return texto(out);
  }

  if (nome === "ler_historico") {
    if (!FONTES[args.fonte]) return texto(`Informe 'fonte': ${Object.keys(FONTES).join(", ")}.`, true);
    const [r] = buscarNumero(base, Number(args.numero), args.fonte);
    if (!r) return texto(`Nenhum enunciado nº ${args.numero} em ${FONTES[args.fonte]}.`);
    if (!r.historico.length) return texto(`${nomeLongo(r)} não tem histórico de redação registrado.`);
    const h = r.historico.map((x) => (x.tipo === "evento" ? `- **${x.texto}**` : `  > ${x.texto}`)).join("\n");
    return texto(`# Histórico — ${nomeLongo(r)}\n\n${h}`);
  }

  return null;
}

// ---------------------------------------------------------------- JSON-RPC / MCP

function rpcOk(id, result) { return { jsonrpc: "2.0", id, result }; }
function rpcErro(id, code, message) { return { jsonrpc: "2.0", id: id ?? null, error: { code, message } }; }

export async function tratarMensagem(msg, env) {
  if (!msg || msg.jsonrpc !== "2.0" || typeof msg.method !== "string") return rpcErro(msg?.id, -32600, "Requisição inválida");
  const ehNotificacao = msg.id === undefined || msg.id === null;
  if (ehNotificacao) return null; // notifications/initialized etc.: nada a responder

  switch (msg.method) {
    case "initialize": {
      const pedida = msg.params?.protocolVersion;
      return rpcOk(msg.id, {
        protocolVersion: VERSOES_PROTOCOLO.includes(pedida) ? pedida : VERSOES_PROTOCOLO[0],
        capabilities: { tools: { listChanged: false } },
        serverInfo: SERVIDOR,
        instructions: INSTRUCOES,
      });
    }
    case "ping":
      return rpcOk(msg.id, {});
    case "tools/list":
      return rpcOk(msg.id, { tools: FERRAMENTAS });
    case "tools/call": {
      try {
        const r = await chamarFerramenta(msg.params?.name, msg.params?.arguments, env);
        if (!r) return rpcErro(msg.id, -32602, `Ferramenta desconhecida: ${msg.params?.name}`);
        return rpcOk(msg.id, r);
      } catch (e) {
        return rpcOk(msg.id, texto(`Erro ao consultar a base: ${e.message}`, true));
      }
    }
    case "resources/list":
      return rpcOk(msg.id, { resources: [] });
    case "prompts/list":
      return rpcOk(msg.id, { prompts: [] });
    default:
      return rpcErro(msg.id, -32601, `Método não suportado: ${msg.method}`);
  }
}

const CORS = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Methods": "POST, GET, OPTIONS, DELETE",
  "Access-Control-Allow-Headers": "Content-Type, Accept, Mcp-Session-Id, Mcp-Protocol-Version, Authorization",
  "Access-Control-Expose-Headers": "Mcp-Session-Id",
};

function json(corpo, status = 200) {
  return new Response(JSON.stringify(corpo), { status, headers: { "Content-Type": "application/json; charset=utf-8", ...CORS } });
}

export default {
  async fetch(request, env = {}) {
    const url = new URL(request.url);
    if (request.method === "OPTIONS") return new Response(null, { status: 204, headers: CORS });

    if (url.pathname === "/" && request.method === "GET") {
      return new Response(
        `${SERVIDOR.title}\n\nServidor MCP. Para usar no Claude, adicione este endereço como conector personalizado:\n${url.origin}/mcp\n`,
        { headers: { "Content-Type": "text/plain; charset=utf-8", ...CORS } },
      );
    }
    if (url.pathname !== "/mcp") return json({ erro: "Não encontrado" }, 404);
    if (request.method === "GET") return new Response("Este servidor não abre fluxo SSE; use POST.", { status: 405, headers: { Allow: "POST", ...CORS } });
    if (request.method === "DELETE") return new Response(null, { status: 204, headers: CORS });
    if (request.method !== "POST") return json(rpcErro(null, -32600, "Use POST"), 405);

    let corpo;
    try {
      corpo = await request.json();
    } catch {
      return json(rpcErro(null, -32700, "JSON inválido"), 400);
    }
    if (Array.isArray(corpo)) {
      const respostas = (await Promise.all(corpo.map((m) => tratarMensagem(m, env)))).filter(Boolean);
      return respostas.length ? json(respostas) : new Response(null, { status: 202, headers: CORS });
    }
    const resp = await tratarMensagem(corpo, env);
    return resp ? json(resp) : new Response(null, { status: 202, headers: CORS });
  },
};
