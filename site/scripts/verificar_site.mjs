/**
 * Verificação do site já construído (pasta dist).
 *
 * Confere o que não pode faltar em nenhuma página: o aviso de independência,
 * a ausência de JavaScript embutido ou de outros sites, a fonte com data em
 * toda figura e os links internos apontando para páginas que existem.
 *
 * Uso: node scripts/verificar_site.mjs
 */

import { existsSync, readdirSync, readFileSync } from "node:fs";
import path from "node:path";
import { pathToFileURL } from "node:url";

const PASTA_DO_SITE = path.resolve("dist");
// Mesmo caminho base usado na construção (por padrão, "/").
const CAMINHO_BASE = (process.env.CAMINHO_BASE ?? "/").replace(/\/$/, "");
const TRECHO_DO_AVISO = "Este site é independente e não oficial";
const AVISO_DA_LICENCA_DA_ANEEL = "Contém dados da ANEEL, disponibilizados sob a licença ODbL 1.0.";
const ARQUIVOS_DO_MAPA = ["mapa/dados.json", "mapa/conjuntos.json"];
const PAGINAS_OBRIGATORIAS = [
  "",
  "ranking/",
  "clima/",
  "metodologia/",
  "seus-direitos/",
  "sobre/",
];

function listarPaginas(pasta) {
  return readdirSync(pasta, { withFileTypes: true }).flatMap((entrada) => {
    const caminho = path.join(pasta, entrada.name);
    if (entrada.isDirectory()) return listarPaginas(caminho);
    return entrada.name.endsWith(".html") ? [caminho] : [];
  });
}

/**
 * Só são aceitos scripts em arquivos do próprio site: é o que a política de
 * segurança de conteúdo libera. Um script embutido ou de outro endereço seria
 * bloqueado pelo navegador e indicaria um erro de construção.
 */
function verificarScripts(conteudo) {
  const problemas = [];
  for (const [marcacao] of conteudo.matchAll(/<script\b[^>]*>/gi)) {
    const problema = conferirScript(/\bsrc="([^"]*)"/.exec(marcacao)?.[1]);
    if (problema) problemas.push(problema);
  }
  if (/\son[a-z]+="/i.test(conteudo.replace(/<svg[\s\S]*?<\/svg>/g, ""))) {
    problemas.push("contém JavaScript em atributo");
  }
  return problemas;
}

/** Problema de um script pelo endereço dele (sem endereço, é script embutido), ou null. */
function conferirScript(endereco) {
  if (!endereco) return "contém JavaScript embutido";
  if (endereco === `${CAMINHO_BASE}/tema.js`) {
    // O tema precisa rodar antes da primeira pintura, fora do pacote do Astro.
    return existsSync(path.join(PASTA_DO_SITE, "tema.js")) ? null : "script ausente: tema.js";
  }
  if (!endereco.startsWith(`${CAMINHO_BASE}/_astro/`)) return `script de fora do site: ${endereco}`;
  return existsSync(path.join(PASTA_DO_SITE, endereco.slice(CAMINHO_BASE.length))) ? null : `script ausente: ${endereco}`;
}

/**
 * Palavra grudada em link: "O<a>ranking</a>" aparece como "Oranking". Acontece
 * quando o texto termina numa linha e o link começa na seguinte, porque a
 * quebra de linha entre os dois não vira espaço no HTML.
 */
function verificarPalavrasGrudadasEmLinks(conteudo) {
  const semBlocosIgnorados = conteudo.replace(/<(script|style|svg)[\s\S]*?<\/\1>/g, "");
  // Também conta como grudado o fechamento de uma marcação de texto colado no
  // link ("</strong><a>"). Uma letra logo depois de </a> pode ser plural
  // legítimo ("<a>conjunto</a>s"); hoje o site não usa isso, então é acusada.
  const grudados = [
    ...semBlocosIgnorados.matchAll(/(?:[\p{L}\p{N},.;:]|<\/(?:strong|em|b|i|span)>)<a\b[^>]*>[^<]{0,30}/gu),
    ...semBlocosIgnorados.matchAll(/<\/a>(?:[\p{L}\p{N}(]|<(?:strong|em|b|i|span)\b)/gu),
  ];
  return grudados.slice(0, 3).map((encontrado) => `palavra grudada em link: "${encontrado[0].replace(/<[^>]*>/g, "").slice(0, 40)}"`);
}

/** Frase grudada na seguinte, como "começaram.As": falta um espaço entre o texto e uma expressão. */
function verificarFrasesGrudadas(conteudo) {
  const texto = conteudo.replace(/<(script|style|svg)[\s\S]*?<\/\1>/g, " ").replace(/<[^>]+>/g, " ");
  return [...texto.matchAll(/\p{Ll}{2,}[.!?]\p{Lu}\p{Ll}*/gu)]
    .slice(0, 3)
    .map(([encontrado]) => `frase grudada na anterior: "${encontrado}"`);
}

function verificarPagina(caminho) {
  return verificarConteudoDaPagina(readFileSync(caminho, "utf-8"));
}

/** Problemas de uma página a partir do HTML dela. */
export function verificarConteudoDaPagina(conteudo) {
  return [
    ...verificarAvisos(conteudo),
    ...verificarScripts(conteudo),
    ...verificarPalavrasGrudadasEmLinks(conteudo),
    ...verificarFrasesGrudadas(conteudo),
    ...(/<meta name="description" content="[^"]+"/.test(conteudo) ? [] : ["sem descrição"]),
    ...verificarFiguras(conteudo),
    ...verificarLinksDaPagina(conteudo),
  ];
}

function verificarAvisos(conteudo) {
  return [
    ...(conteudo.includes(TRECHO_DO_AVISO) ? [] : ["sem o aviso de independência"]),
    ...(conteudo.includes(AVISO_DA_LICENCA_DA_ANEEL) ? [] : ["sem o aviso da licença ODbL"]),
  ];
}

/** Toda figura precisa de fonte com data e, se usa dados da ANEEL, do aviso da ODbL. */
function verificarFiguras(conteudo) {
  const problemas = [];
  for (const figuraNoHtml of conteudo.match(/<figure[\s\S]*?<\/figure>/g) ?? []) {
    const figura = figuraNoHtml + buscarFonteExterna(conteudo, figuraNoHtml);
    if (!/class="fonte[\s\S]*?dados de \d{2}\/\d{2}\/\d{4}/.test(figura)) {
      problemas.push("figura sem fonte ou sem data de atualização");
    }
    if (figura.includes(">ANEEL, ") && !figura.includes(AVISO_DA_LICENCA_DA_ANEEL)) {
      problemas.push("figura com dados da ANEEL sem o aviso da licença ODbL");
    }
  }
  return problemas;
}

/**
 * Uma figura pode indicar a fonte em outro ponto da página (data-fonte-em),
 * como o mapa preso da história, cuja fonte fica depois dos passos.
 */
function buscarFonteExterna(conteudo, figuraNoHtml) {
  const idDaFonte = /data-fonte-em="([^"]+)"/.exec(figuraNoHtml)?.[1];
  if (!idDaFonte) return "";
  return new RegExp(`<p class="fonte"[^>]*id="${idDaFonte}"[\\s\\S]*?</p>`).exec(conteudo)?.[0] ?? "";
}

/** Links internos dentro do caminho base e apontando para páginas que existem. */
function verificarLinksDaPagina(conteudo) {
  const problemas = [];
  for (const [, endereco] of conteudo.matchAll(/href="(\/[^"#]*)(?:#[^"]*)?"/g)) {
    if (!endereco.startsWith(`${CAMINHO_BASE}/`)) {
      problemas.push(`link interno fora do caminho base: ${endereco}`);
      continue;
    }
    const caminhoNoSite = endereco.slice(CAMINHO_BASE.length);
    const pagina = caminhoNoSite.endsWith("/") ? "index.html" : "";
    const destino = path.join(PASTA_DO_SITE, decodeURIComponent(caminhoNoSite), pagina);
    if (!existsSync(destino)) problemas.push(`link interno quebrado: ${endereco}`);
  }
  return problemas;
}

function verificarSite() {
  const problemas = [];
  for (const pagina of PAGINAS_OBRIGATORIAS) {
    if (!existsSync(path.join(PASTA_DO_SITE, pagina, "index.html"))) {
      problemas.push(`página ausente: /${pagina}`);
    }
  }
  const paginasDeMunicipio = listarPaginas(PASTA_DO_SITE).filter((caminho) =>
    caminho.includes(`${path.sep}municipio${path.sep}`),
  );
  if (paginasDeMunicipio.length === 0) problemas.push("nenhuma página de município");
  for (const arquivoDoMapa of ARQUIVOS_DO_MAPA) {
    if (!existsSync(path.join(PASTA_DO_SITE, arquivoDoMapa))) {
      problemas.push(`arquivo do mapa ausente: /${arquivoDoMapa}`);
    }
  }

  for (const caminho of listarPaginas(PASTA_DO_SITE)) {
    for (const problema of verificarPagina(caminho)) {
      problemas.push(`${path.relative(PASTA_DO_SITE, caminho)}: ${problema}`);
    }
  }
  return problemas;
}

function principal() {
  const problemas = verificarSite();
  if (problemas.length > 0) {
    console.error(problemas.join("\n"));
    process.exit(1);
  }
  console.log(`Site verificado: ${listarPaginas(PASTA_DO_SITE).length} páginas sem problemas.`);
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) principal();
