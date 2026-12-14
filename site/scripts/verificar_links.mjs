/**
 * Verificador de links do site construído (execute "npm run build" antes).
 *
 * Links internos: todo href e src que aponta para o próprio site precisa
 * existir em dist, e uma âncora (#trecho) precisa existir na página de
 * destino. Sempre roda e não usa a rede.
 *
 * Links externos (com --externos): cada endereço é pedido uma vez, com um
 * nome genérico de cliente, até 4 por vez e com tempo limite generoso, porque
 * os sites do governo costumam responder devagar ou recusar robôs. Só um 404
 * ou 410 reprova; demora, recusa (403, 429) e erro do servidor viram aviso.
 * O resultado fica em cache por 7 dias (falhas, por 1 dia) em .cache/.
 */
import { existsSync, mkdirSync, readdirSync, readFileSync, statSync, writeFileSync } from "node:fs";
import path from "node:path";
import { pathToFileURL } from "node:url";

const PASTA_DO_SITE = path.resolve("dist");
// Mesmo caminho base usado na construção (por padrão, "/"), sem a barra final.
const CAMINHO_BASE = (process.env.CAMINHO_BASE ?? "/").replace(/\/$/, "");
const ARQUIVO_DE_CACHE = path.resolve(".cache", "links-externos.json");
const CLIENTE = "verificador-de-links-do-site";
const TEMPO_LIMITE_EM_MILISSEGUNDOS = 20_000;
const TENTATIVAS = 3;
const PEDIDOS_SIMULTANEOS = 4;
const VALIDADE_DO_CACHE_EM_DIAS = { ok: 7, aviso: 1 };
const CODIGOS_QUE_REPROVAM = new Set([404, 410]);
const MILISSEGUNDOS_POR_DIA = 86_400_000;

/** Lista os arquivos HTML do site, com o caminho relativo à pasta dist. */
export function listarPaginas(pastaDoSite) {
  return readdirSync(pastaDoSite, { recursive: true })
    .map(String)
    .filter((arquivo) => arquivo.endsWith(".html"));
}

/**
 * Extrai os endereços de href e src de uma página. O conteúdo de script e de
 * estilo embutidos sai antes, porque pode trazer texto parecido com um link.
 * O build do Astro sempre escreve os atributos entre aspas duplas.
 */
export function extrairEnderecos(html) {
  const semBlocosEmbutidos = html.replace(/<(script|style)\b[^>]*>[\s\S]*?<\/\1>/g, "");
  return [...semBlocosEmbutidos.matchAll(/\s(?:href|src)="([^"]+)"/g)].map((encontrado) =>
    encontrado[1].replaceAll("&amp;", "&"),
  );
}

/** Diz se o endereço sai do site: outro esquema (https:, mailto:) ou outro servidor (//). */
function ehEnderecoExterno(endereco) {
  return /^[a-z][a-z0-9+.-]*:/i.test(endereco) || endereco.startsWith("//");
}

/** Caminho dentro de dist: sem o caminho base, sem a barra inicial e com index.html nas pastas. */
function caminhoDentroDoSite(caminhoDoEndereco, caminhoBase) {
  const semBase =
    caminhoBase && caminhoDoEndereco.startsWith(`${caminhoBase}/`)
      ? caminhoDoEndereco.slice(caminhoBase.length)
      : caminhoDoEndereco;
  const relativo = semBase.replace(/^\//, "");
  return relativo === "" || relativo.endsWith("/") ? `${relativo}index.html` : relativo;
}

/**
 * Converte um endereço interno no arquivo de dist e na âncora, ou null para
 * externos e esquemas como mailto. Lança URIError se a codificação for inválida.
 */
export function resolverEnderecoInterno(endereco, paginaDeOrigem, caminhoBase = "") {
  if (ehEnderecoExterno(endereco)) return null;
  const url = new URL(endereco, `https://site.local${caminhoBase}/${paginaDeOrigem}`);
  return {
    arquivo: caminhoDentroDoSite(decodeURIComponent(url.pathname), caminhoBase),
    ancora: url.hash ? decodeURIComponent(url.hash.slice(1)) : null,
  };
}

/** Lê os ids de cada página uma vez só, para conferir as âncoras. */
function criarLeitorDeIds(pastaDoSite) {
  const idsPorArquivo = new Map();
  return (arquivo) => {
    if (!idsPorArquivo.has(arquivo)) {
      const html = readFileSync(path.join(pastaDoSite, arquivo), "utf-8");
      idsPorArquivo.set(arquivo, new Set([...html.matchAll(/\sid="([^"]+)"/g)].map((encontrado) => encontrado[1])));
    }
    return idsPorArquivo.get(arquivo);
  };
}

/** Arquivo de dist que o destino aponta; uma pasta vira o index.html dela. */
function arquivoDoDestino(pastaDoSite, arquivo) {
  const caminhoCompleto = path.join(pastaDoSite, arquivo);
  return existsSync(caminhoCompleto) && statSync(caminhoCompleto).isDirectory()
    ? path.join(arquivo, "index.html")
    : arquivo;
}

/** Problema de um link interno, ou null quando ele está certo. */
function conferirLinkInterno(pastaDoSite, pagina, endereco, caminhoBase, lerIds) {
  let destino;
  try {
    destino = resolverEnderecoInterno(endereco, pagina, caminhoBase);
  } catch {
    return `${pagina}: link para ${endereco}, com codificação inválida`;
  }
  if (!destino) return null;
  const arquivo = arquivoDoDestino(pastaDoSite, destino.arquivo);
  if (!existsSync(path.join(pastaDoSite, arquivo))) return `${pagina}: link para ${endereco}, que não existe`;
  const ancoraFaltando = destino.ancora && arquivo.endsWith(".html") && !lerIds(arquivo).has(destino.ancora);
  return ancoraFaltando ? `${pagina}: link para ${endereco}, sem o trecho #${destino.ancora} na página` : null;
}

/** Confere os links internos de todas as páginas e devolve a lista de problemas. */
export function verificarLinksInternos(pastaDoSite, caminhoBase = "") {
  const lerIds = criarLeitorDeIds(pastaDoSite);
  const problemas = [];
  for (const pagina of listarPaginas(pastaDoSite)) {
    const html = readFileSync(path.join(pastaDoSite, pagina), "utf-8");
    for (const endereco of new Set(extrairEnderecos(html))) {
      const problema = conferirLinkInterno(pastaDoSite, pagina, endereco, caminhoBase, lerIds);
      if (problema) problemas.push(problema);
    }
  }
  return problemas;
}

/** Classifica a resposta de um endereço externo: ok, aviso (tolerado) ou erro. */
export function classificarResposta(codigo) {
  if (codigo === null) return "aviso";
  if (CODIGOS_QUE_REPROVAM.has(codigo)) return "erro";
  return codigo < 400 ? "ok" : "aviso";
}

async function pedir(endereco, metodo) {
  const resposta = await fetch(endereco, {
    method: metodo,
    redirect: "follow",
    headers: { "User-Agent": CLIENTE },
    signal: AbortSignal.timeout(TEMPO_LIMITE_EM_MILISSEGUNDOS),
  });
  return resposta.status;
}

/** Pede o endereço (HEAD e, se o servidor não aceitar, GET), com novas tentativas para falhas passageiras. */
async function consultarEndereco(endereco) {
  let codigo = null;
  for (let tentativa = 1; tentativa <= TENTATIVAS; tentativa++) {
    try {
      codigo = await pedir(endereco, "HEAD");
      if (codigo === 405 || codigo === 403 || codigo >= 500) codigo = await pedir(endereco, "GET");
      if (codigo < 500 && codigo !== 429) return codigo;
    } catch {
      codigo = null;
    }
    await new Promise((resolver) => setTimeout(resolver, 1000 * tentativa));
  }
  return codigo;
}

function lerCache() {
  return existsSync(ARQUIVO_DE_CACHE) ? JSON.parse(readFileSync(ARQUIVO_DE_CACHE, "utf-8")) : {};
}

function aindaValido(registro, agora) {
  const diasDeValidade = registro.classificacao === "ok" ? VALIDADE_DO_CACHE_EM_DIAS.ok : VALIDADE_DO_CACHE_EM_DIAS.aviso;
  return agora - registro.verificadoEm < diasDeValidade * MILISSEGUNDOS_POR_DIA;
}

async function verificarLinksExternos(pastaDoSite) {
  const enderecos = new Set();
  for (const pagina of listarPaginas(pastaDoSite)) {
    for (const endereco of extrairEnderecos(readFileSync(path.join(pastaDoSite, pagina), "utf-8"))) {
      if (/^https?:\/\//.test(endereco)) enderecos.add(endereco.split("#")[0]);
    }
  }
  const cache = lerCache();
  const agora = Date.now();
  const pendentes = [...enderecos].filter((endereco) => !cache[endereco] || !aindaValido(cache[endereco], agora));
  // Fila contínua com até 4 pedidos ao mesmo tempo: um site lento não segura os outros.
  const consultarProximo = async () => {
    for (let endereco = pendentes.shift(); endereco; endereco = pendentes.shift()) {
      const codigo = await consultarEndereco(endereco);
      cache[endereco] = { codigo, classificacao: classificarResposta(codigo), verificadoEm: agora };
    }
  };
  await Promise.all(Array.from({ length: PEDIDOS_SIMULTANEOS }, consultarProximo));
  mkdirSync(path.dirname(ARQUIVO_DE_CACHE), { recursive: true });
  writeFileSync(ARQUIVO_DE_CACHE, JSON.stringify(cache, null, 2));
  const resultados = [...enderecos].map((endereco) => ({ endereco, ...cache[endereco] }));
  return {
    quantidade: enderecos.size,
    erros: resultados.filter((resultado) => resultado.classificacao === "erro"),
    avisos: resultados.filter((resultado) => resultado.classificacao === "aviso"),
  };
}

async function principal() {
  const problemas = verificarLinksInternos(PASTA_DO_SITE, CAMINHO_BASE);
  for (const problema of problemas) console.error(problema);
  let errosExternos = [];
  if (process.argv.includes("--externos")) {
    const externos = await verificarLinksExternos(PASTA_DO_SITE);
    for (const aviso of externos.avisos) console.warn(`aviso: ${aviso.endereco} respondeu ${aviso.codigo ?? "sem resposta"}`);
    for (const erro of externos.erros) console.error(`erro: ${erro.endereco} respondeu ${erro.codigo}`);
    errosExternos = externos.erros;
    console.log(`${externos.quantidade} links externos: ${externos.erros.length} quebrados, ${externos.avisos.length} com aviso.`);
  }
  if (problemas.length > 0 || errosExternos.length > 0) process.exit(1);
  console.log(`Links internos conferidos em ${listarPaginas(PASTA_DO_SITE).length} páginas, sem problemas.`);
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) await principal();
