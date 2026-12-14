/**
 * Gráfico pequeno do painel: a série anual do indicador escolhido, com o ano
 * do mapa marcado. Anos parciais ou de formato novo não entram na linha: viram
 * pontos vazados e tracejados à parte, para não sugerir uma tendência.
 */
import { scaleLinear } from "d3-scale";
import { type Selection, select } from "d3-selection";

import type { ValorDoMapa } from "../tipos.ts";

const MARGEM = { topo: 10, direita: 10, base: 18, esquerda: 10 };
const RAIO_DO_PONTO = 4;

export interface SerieAnual {
  valores: ValorDoMapa[];
  anos: number[];
  /** Anos parciais ou de formato novo: pontos vazados, fora da linha. */
  anosSeparados: number[];
  posicaoDoAno: number;
  /** Texto para leitor de tela com todos os valores. */
  descricao: string;
}

type Escala = (valor: number) => number;

export function desenharSerieAnual(svg: SVGSVGElement, serie: SerieAnual): void {
  const { valores, anos, anosSeparados, posicaoDoAno, descricao } = serie;
  const ehSeparado = (posicao: number) => anosSeparados.includes(anos[posicao]);
  const { width: largura, height: altura } = svg.viewBox.baseVal;
  const valoresPresentes = valores.filter((valor): valor is number => valor !== null);
  const posicaoHorizontal = scaleLinear()
    .domain([0, anos.length - 1])
    .range([MARGEM.esquerda, largura - MARGEM.direita]);
  const posicaoVertical = scaleLinear()
    // O eixo começa no zero para a inclinação da linha não exagerar a variação.
    .domain([0, Math.max(1, ...valoresPresentes)])
    .range([altura - MARGEM.base, MARGEM.topo]);

  const desenho = select(svg).attr("aria-label", descricao);
  desenho.selectAll("*").remove();
  const valoresDaLinha = valores.map((valor, posicao) => (ehSeparado(posicao) ? null : valor));
  desenho
    .append("path")
    .attr("class", "linha-da-serie")
    .attr("d", montarLinha(valoresDaLinha, posicaoHorizontal, posicaoVertical));
  const pontosSeparados = valores.flatMap((valor, posicao) => (ehSeparado(posicao) && valor !== null ? [{ posicao, valor }] : []));
  desenharPontos(desenho, "ponto-separado", pontosSeparados, posicaoHorizontal, posicaoVertical);
  const valorDoAno = valores[posicaoDoAno];
  // Ano sem dado fica sem marca: a lista de pontos do ano fica vazia.
  const pontoDoAno = valorDoAno === null ? [] : [{ posicao: posicaoDoAno, valor: valorDoAno }];
  desenharPontos(desenho, "ponto-do-ano", pontoDoAno, posicaoHorizontal, posicaoVertical);
  desenho
    .selectAll("text")
    .data([0, anos.length - 1])
    .join("text")
    .attr("x", (posicao) => posicaoHorizontal(posicao))
    .attr("y", altura - 4)
    .attr("text-anchor", (posicao) => (posicao === 0 ? "start" : "end"))
    .text((posicao) => anos[posicao]);
}

function desenharPontos(
  desenho: Selection<SVGSVGElement, unknown, null, undefined>,
  classe: string,
  pontos: { posicao: number; valor: number }[],
  posicaoHorizontal: Escala,
  posicaoVertical: Escala,
): void {
  desenho
    .selectAll(`circle.${classe}`)
    .data(pontos)
    .join("circle")
    .attr("class", classe)
    .attr("r", RAIO_DO_PONTO)
    .attr("cx", (ponto) => posicaoHorizontal(ponto.posicao))
    .attr("cy", (ponto) => posicaoVertical(ponto.valor));
}

/** Liga os anos com valor; um ano sem dado interrompe a linha em vez de virar zero. */
function montarLinha(
  valores: ValorDoMapa[],
  posicaoHorizontal: (posicao: number) => number,
  posicaoVertical: (valor: number) => number,
): string {
  let anteriorTinhaValor = false;
  return valores
    .map((valor, posicao) => {
      if (valor === null) {
        anteriorTinhaValor = false;
        return "";
      }
      const comando = anteriorTinhaValor ? "L" : "M";
      anteriorTinhaValor = true;
      return `${comando}${posicaoHorizontal(posicao).toFixed(1)},${posicaoVertical(valor).toFixed(1)}`;
    })
    .join("");
}
