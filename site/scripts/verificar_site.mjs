/**
 * Verificação do site já construído (pasta dist).
 *
 * Confere o que não pode faltar em nenhuma página: o aviso de independência,
 * a ausência de JavaScript, a fonte com data em toda figura e os links
 * internos apontando para páginas que existem.
 *
 * Uso: node scripts/verificar_site.mjs
 */

import { existsSync, readdirSync, readFileSync } from "node:fs";
import path from "node:path";

const PASTA_DO_SITE = path.resolve("dist");
// Mesmo caminho base usado na construção (por exemplo "/repositorio/" no GitHub Pages).
const CAMINHO_BASE = (process.env.CAMINHO_BASE ?? "/").replace(/\/$/, "");
const TRECHO_DO_AVISO = "Este site é independente e não oficial";
const PAGINAS_OBRIGATORIAS = ["", "ranking/", "clima/", "metodologia/", "seus-direitos/"];

function listarPaginas(pasta) {
  return readdirSync(pasta, { withFileTypes: true }).flatMap((entrada) => {
    const caminho = path.join(pasta, entrada.name);
    if (entrada.isDirectory()) return listarPaginas(caminho);
    return entrada.name.endsWith(".html") ? [caminho] : [];
  });
}

function verificarPagina(caminho) {
  const conteudo = readFileSync(caminho, "utf-8");
  const problemas = [];
  if (!conteudo.includes(TRECHO_DO_AVISO)) problemas.push("sem o aviso de independência");
  if (/<script/i.test(conteudo)) problemas.push("contém JavaScript");
  if (!/<meta name="description" content="[^"]+"/.test(conteudo)) problemas.push("sem descrição");

  for (const figura of conteudo.match(/<figure[\s\S]*?<\/figure>/g) ?? []) {
    if (!/class="fonte[\s\S]*?dados de \d{2}\/\d{2}\/\d{4}/.test(figura)) {
      problemas.push("figura sem fonte ou sem data de atualização");
    }
  }
  for (const [, endereco] of conteudo.matchAll(/href="(\/[^"#]*)(?:#[^"]*)?"/g)) {
    if (!endereco.startsWith(`${CAMINHO_BASE}/`)) {
      problemas.push(`link interno fora do caminho base: ${endereco}`);
      continue;
    }
    const caminhoNoSite = endereco.slice(CAMINHO_BASE.length);
    const destino = path.join(
      PASTA_DO_SITE,
      caminhoNoSite,
      caminhoNoSite.endsWith("/") ? "index.html" : "",
    );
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

  for (const caminho of listarPaginas(PASTA_DO_SITE)) {
    for (const problema of verificarPagina(caminho)) {
      problemas.push(`${path.relative(PASTA_DO_SITE, caminho)}: ${problema}`);
    }
  }
  return problemas;
}

const problemas = verificarSite();
if (problemas.length > 0) {
  console.error(problemas.join("\n"));
  process.exit(1);
}
console.log(`Site verificado: ${listarPaginas(PASTA_DO_SITE).length} páginas sem problemas.`);
