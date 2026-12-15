/**
 * Cada número exibido nas páginas construídas é o valor calculado nos dados
 * processados, com a formatação da regra única. Se uma página mostrar outro
 * valor (um cálculo duplicado no site, um arredondamento diferente, um texto
 * esquecido), o teste falha.
 *
 * Confere Toledo e cinco municípios escolhidos de forma fixa (um a cada 80 na
 * ordem alfabética), a página do clima do estado e a do ranking.
 * Precisa de "npm run build" antes.
 */
import assert from "node:assert/strict";
import { existsSync, readdirSync, readFileSync } from "node:fs";
import path from "node:path";
import test from "node:test";

import { calcularParcelaEmTempoBom } from "../src/dados/percentual_em_tempo_bom.ts";
import type { ClimaDoEstado, DadosDoMunicipio, Ranking } from "../src/dados/tipos.ts";
import {
  formatarInteiro,
  formatarInterrupcoesPorDia,
  formatarNumero,
  formatarPercentual,
  formatarPercentualDeZeroACem,
  formatarRazao,
} from "../src/formatacao.ts";

const PASTA_DO_SITE = path.resolve("dist");
const PASTA_DOS_DADOS = path.resolve("..", "data", "processed");
const INTERVALO_DA_AMOSTRA = 80;
const construido = { skip: !existsSync(PASTA_DO_SITE) };

const lerDados = <Tipo>(arquivo: string) =>
  JSON.parse(readFileSync(path.join(PASTA_DOS_DADOS, arquivo), "utf-8")) as Tipo;
const lerPagina = (endereco: string) => readFileSync(path.join(PASTA_DO_SITE, endereco, "index.html"), "utf-8");
// O HTML pode quebrar o texto em várias linhas; espaços repetidos viram um.
const normalizar = (html: string) => html.replace(/\s+/g, " ");

function escolherMunicipios(): string[] {
  const todos = readdirSync(path.join(PASTA_DOS_DADOS, "municipios"))
    .map((arquivo) => arquivo.replace(/\.json$/, ""))
    .sort();
  const sorteados = todos.filter((_, posicao) => posicao % INTERVALO_DA_AMOSTRA === 0).slice(0, 5);
  return ["toledo", ...sorteados.filter((endereco) => endereco !== "toledo")];
}

function conferirPresenca(pagina: string, esperados: [string, string][], onde: string): void {
  const texto = normalizar(pagina);
  const ausentes = esperados.filter(([, valor]) => !texto.includes(valor));
  assert.deepEqual(ausentes, [], `${onde}: números que não aparecem como calculados`);
}

function numerosDoClima(municipio: DadosDoMunicipio): [string, string][] {
  const tipo = (nome: string) => municipio.clima.resumo.find((linha) => linha.tipo_de_dia === nome);
  const numeros: [string, string][] = [];
  for (const nome of ["clima_severo", "tempo_bom"]) {
    const resumo = tipo(nome);
    if (resumo?.dias) numeros.push([`${nome} por dia`, formatarInterrupcoesPorDia(resumo.interrupcoes_por_dia)]);
  }
  const parcela = calcularParcelaEmTempoBom(municipio.clima.resumo);
  if (parcela !== null) numeros.push(["parcela em tempo bom", formatarPercentual(parcela)]);
  for (const estacao of municipio.estacoes_meteorologicas.filter((linha) => linha.dias_usados > 0)) {
    numeros.push([`dias da estação ${estacao.codigo_inmet}`, `${formatarInteiro(estacao.dias_usados)} dias`]);
  }
  return numeros;
}

function numerosDosConjuntos(municipio: DadosDoMunicipio, ranking: Ranking): [string, string][] {
  return municipio.conjuntos.flatMap((conjunto) => {
    const doAno = conjunto.indicadores_por_ano.find((linha) => linha.ano === ranking.ano_de_referencia);
    if (!doAno || doAno.dec === null) return [];
    const posicao = ranking.conjuntos.find((linha) => linha.codigo_do_conjunto === conjunto.codigo_do_conjunto);
    const numeros: [string, string][] = [[`DEC de ${conjunto.nome_do_conjunto}`, `${formatarNumero(doAno.dec)} h`]];
    if (posicao) numeros.push([`posição de ${conjunto.nome_do_conjunto}`, `${posicao.posicao}º de ${ranking.conjuntos.length}`]);
    return numeros;
  });
}

const ranking = lerDados<Ranking>("ranking_de_conjuntos.json");

for (const endereco of escolherMunicipios()) {
  test(`a página de ${endereco} mostra os números calculados`, construido, () => {
    const municipio = lerDados<DadosDoMunicipio>(`municipios/${endereco}.json`);
    const esperados = [...numerosDoClima(municipio), ...numerosDosConjuntos(municipio, ranking)];
    if (municipio.municipio.populacao !== null) {
      esperados.push(["população", `${formatarInteiro(municipio.municipio.populacao)} habitantes`]);
    }

    assert.ok(esperados.length > 0, `${endereco}: nenhum número conferido`);
    conferirPresenca(lerPagina(`municipio/${endereco}`), esperados, endereco);
  });
}

test("a página do clima do estado mostra os números calculados", construido, () => {
  const clima = lerDados<ClimaDoEstado>("clima_do_estado.json");
  const emUso = clima.sensibilidade.find((linha) => linha.limiares_em_uso);
  assert.ok(emUso);

  conferirPresenca(
    lerPagina("clima"),
    [
      ["severo por dia", formatarInterrupcoesPorDia(emUso.interrupcoes_por_dia_em_clima_severo)],
      ["tempo bom por dia", formatarInterrupcoesPorDia(emUso.interrupcoes_por_dia_em_tempo_bom)],
      ["percentual em tempo bom", formatarPercentualDeZeroACem(emUso.percentual_em_tempo_bom)],
      ["razão em destaque", `${formatarRazao(emUso.razao_ajustada ?? null)} vezes`],
      ...clima.razao_por_metodo.map((linha): [string, string] => [
        `razão ${linha.unidade}/${linha.comparacao}`,
        `<td>${formatarRazao(linha.razao)} vezes</td>`,
      ]),
      ["conjuntos", `${formatarInteiro(clima.quantidade_de_conjuntos)} conjuntos`],
    ],
    "clima",
  );
});

test("o ranking mostra quantos conjuntos ficaram acima do limite", construido, () => {
  const acima = ranking.conjuntos.filter((linha) => (linha.razao_de_dec ?? 0) > 1).length;

  conferirPresenca(
    lerPagina("ranking"),
    [["acima do limite", `${acima} dos ${ranking.conjuntos.length} conjuntos tiveram DEC acima do limite`]],
    "ranking",
  );
});
