/**
 * Regra única de arredondamento: cada grandeza tem um número de casas, aplicado
 * só na exibição (os dados guardam quatro casas). Um mesmo valor nunca pode
 * aparecer no site com arredondamentos diferentes.
 *
 * O teste do site construído precisa de "npm run build" antes.
 */
import assert from "node:assert/strict";
import { existsSync, readdirSync, readFileSync } from "node:fs";
import path from "node:path";
import test from "node:test";

import { CASAS_DECIMAIS, formatarPercentualDeZeroACem, formatarRazao } from "../src/formatacao.ts";

const PASTA_DO_CODIGO = path.resolve("src");
const PASTA_DO_SITE = path.resolve("dist");
const PASTA_DOS_DADOS = path.resolve("..", "data", "processed");

// Grandezas que só podem ser formatadas pelas funções da regra única.
const GRANDEZAS_COM_REGRA = /formatarNumero\([^)]*(razao_entre|Razao\b|menorRazao|maiorRazao|percentual_em_tempo_bom|PercentualEmTempoBom|interrupcoes_por_dia|porDia)/;

function listarArquivos(pasta: string): string[] {
  return readdirSync(pasta, { withFileTypes: true }).flatMap((entrada) => {
    const caminho = path.join(pasta, entrada.name);
    return entrada.isDirectory() ? listarArquivos(caminho) : [caminho];
  });
}

test("a regra única fixa as casas de cada grandeza", () => {
  assert.deepEqual(CASAS_DECIMAIS, { razao: 1, percentual: 0, interrupcoesPorDia: 1 });
  assert.equal(formatarRazao(3.7159), "3,7");
  assert.equal(formatarPercentualDeZeroACem(79.8544), "80%");
});

test("nenhum componente formata razão, percentual em tempo bom ou interrupções por dia por conta própria", () => {
  const avulsos = listarArquivos(PASTA_DO_CODIGO)
    .filter((arquivo) => /\.(astro|ts)$/.test(arquivo) && !arquivo.endsWith("formatacao.ts"))
    .flatMap((arquivo) =>
      readFileSync(arquivo, "utf-8")
        .split("\n")
        .map((linha, posicao) => ({ linha, local: `${path.relative(PASTA_DO_CODIGO, arquivo)}:${posicao + 1}` }))
        .filter(({ linha }) => GRANDEZAS_COM_REGRA.test(linha))
        .map(({ local }) => local),
    );

  assert.deepEqual(avulsos, []);
});

/** Todas as grafias possíveis de um valor, de 0 a 4 casas, no padrão brasileiro. */
function grafiasPossiveis(valor: number, sufixo: string): string[] {
  return [0, 1, 2, 3, 4].map(
    (casas) =>
      `${valor.toLocaleString("pt-BR", { minimumFractionDigits: casas, maximumFractionDigits: casas })}${sufixo}`,
  );
}

test("na página de Toledo, a razão e o percentual em tempo bom aparecem com um só arredondamento", { skip: !existsSync(PASTA_DO_SITE) }, () => {
  const toledo = JSON.parse(readFileSync(path.join(PASTA_DOS_DADOS, "municipios", "toledo.json"), "utf-8"));
  const emUso = toledo.clima.sensibilidade.find((linha: { limiares_em_uso: boolean }) => linha.limiares_em_uso);
  const pagina = readFileSync(path.join(PASTA_DO_SITE, "municipio", "toledo", "index.html"), "utf-8");

  for (const [valor, sufixo, esperado] of [
    [emUso.razao_entre_clima_severo_e_tempo_bom, " vezes", `${formatarRazao(emUso.razao_entre_clima_severo_e_tempo_bom)} vezes`],
    [emUso.percentual_em_tempo_bom, "%", formatarPercentualDeZeroACem(emUso.percentual_em_tempo_bom)],
  ] as const) {
    const encontradas = new Set(grafiasPossiveis(valor, sufixo).filter((grafia) => pagina.includes(grafia)));
    assert.deepEqual([...encontradas], [esperado], `${valor} aparece como ${[...encontradas].join(", ")}`);
  }
});
