/**
 * Gráfico pequeno do painel: a série anual do indicador escolhido, com o ano
 * do mapa marcado. Anos parciais ou de formato novo não entram na linha: viram
 * pontos vazados e tracejados à parte, para não sugerir uma tendência.
 */
import { scaleLinear } from "d3-scale";
import { select } from "d3-selection";

import type { ValorDoMapa } from "../tipos.ts";

const MARGEM = { topo: 10, direita: 10, base: 18, esquerda: 10 };
const RAIO_DO_PONTO = 4;

export function desenharSerieAnual(
  svg: SVGSVGElement,
  valores: ValorDoMapa[],
  anos: number[],
  anosSeparados: number[],
  posicaoDoAno: number,
  descricao: string,
): void {
  const ehSeparado = (posicao: number) => anosSeparados.includes(anos[posicao]);
  const valoresDaLinha = valores.map((valor, posicao) => (ehSeparado(posicao) ? null : valor));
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
  desenho
    .append("path")
    .attr("class", "linha-da-serie")
    .attr("d", montarLinha(valoresDaLinha, posicaoHorizontal, posicaoVertical));
  desenho
    .selectAll("circle.ponto-separado")
    .data(valores.flatMap((valor, posicao) => (ehSeparado(posicao) && valor !== null ? [{ posicao, valor }] : [])))
    .join("circle")
    .attr("class", "ponto-separado")
    .attr("r", RAIO_DO_PONTO)
    .attr("cx", (ponto) => posicaoHorizontal(ponto.posicao))
    .attr("cy", (ponto) => posicaoVertical(ponto.valor));

  const valorDoAno = valores[posicaoDoAno];
  if (valorDoAno !== null) {
    desenho
      .append("circle")
      .attr("class", "ponto-do-ano")
      .attr("r", RAIO_DO_PONTO)
      .attr("cx", posicaoHorizontal(posicaoDoAno))
      .attr("cy", posicaoVertical(valorDoAno));
  }
  desenho
    .selectAll("text")
    .data([0, anos.length - 1])
    .join("text")
    .attr("x", (posicao) => posicaoHorizontal(posicao))
    .attr("y", altura - 4)
    .attr("text-anchor", (posicao) => (posicao === 0 ? "start" : "end"))
    .text((posicao) => anos[posicao]);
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
