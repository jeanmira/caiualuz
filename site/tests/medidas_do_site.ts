/**
 * Medidas do site construído (pasta dist) usadas por mais de um teste: o
 * JavaScript que uma página carrega e o tamanho dele comprimido.
 */
import { readFileSync } from "node:fs";
import path from "node:path";
import { gzipSync } from "node:zlib";

const PASTA_DO_SITE = path.resolve("dist");

/** Arquivos JavaScript que uma página carrega: os dos scripts e tudo o que eles importam. */
export function listarJavaScriptDaPagina(html: string): string[] {
  const pendentes = [...html.matchAll(/<script type="module" src="[^"]*\/_astro\/([^"]+\.js)"/g)].map(
    (encontrado) => encontrado[1],
  );
  const vistos = new Set<string>();
  while (pendentes.length > 0) {
    const arquivo = pendentes.pop() ?? "";
    if (vistos.has(arquivo)) continue;
    vistos.add(arquivo);
    const conteudo = readFileSync(path.join(PASTA_DO_SITE, "_astro", arquivo), "utf-8");
    for (const [, importado] of conteudo.matchAll(/(?:from|import)\s*"\.\/([^"]+\.js)"/g)) {
      pendentes.push(importado);
    }
  }
  return [...vistos];
}

export function medirJavaScriptComprimido(html: string): number {
  return listarJavaScriptDaPagina(html).reduce(
    (soma, arquivo) => soma + gzipSync(readFileSync(path.join(PASTA_DO_SITE, "_astro", arquivo))).length,
    0,
  );
}
