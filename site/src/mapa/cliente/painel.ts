/** Painel com o resumo da forma selecionada: lateral no computador, gaveta no celular. */
import { interpolateNumber } from "d3-interpolate";
import { select } from "d3-selection";
import "d3-transition";

import { montarNomeDoIndicador } from "../descricao.ts";
import { formatarValorDoIndicador } from "../indicadores.ts";
import type { CamadaDoMapa, ItemDoMapa } from "../tipos.ts";
import { desenharSerieAnual } from "./serie_anual.ts";

export interface ConteudoDoPainel {
  item: ItemDoMapa;
  camada: CamadaDoMapa;
  posicaoDoIndicador: number;
  posicaoDoAno: number;
  anos: number[];
  /** Anos parciais ou de formato novo: ficam fora da linha da série, como pontos à parte. */
  anosSeparados: number[];
  rotuloDoAno: string;
  /** Aviso sobre anos incompletos, mostrado junto do gráfico; vazio quando não há. */
  notaDaSerie: string;
}

export interface Painel {
  /** Mostra o painel; os números contam do zero até o valor. */
  abrir(conteudo: ConteudoDoPainel): void;
  /** Troca o conteúdo sem repetir a contagem (por exemplo, ao mudar o ano). */
  atualizar(conteudo: ConteudoDoPainel): void;
  fechar(): void;
  elemento: HTMLElement;
}

export function criarPainel(
  elemento: HTMLElement,
  duracaoEmMilissegundos: number,
  aoFechar: () => void,
): Painel {
  const buscar = <Tipo extends Element>(seletor: string): Tipo => {
    const encontrado = elemento.querySelector<Tipo>(seletor);
    if (!encontrado) throw new Error(`O painel do mapa não tem o elemento ${seletor}.`);
    return encontrado;
  };
  const titulo = buscar<HTMLElement>("[data-nome]");
  const descricao = buscar<HTMLElement>("[data-descricao]");
  const anoDosValores = buscar<HTMLElement>("[data-ano-do-painel]");
  const listaDeValores = buscar<HTMLElement>("[data-valores]");
  const tituloDaSerie = buscar<HTMLElement>("[data-titulo-da-serie]");
  const graficoDaSerie = buscar<SVGSVGElement>("[data-serie]");
  const linkDaPagina = buscar<HTMLAnchorElement>("[data-pagina]");
  buscar<HTMLButtonElement>("[data-fechar]").addEventListener("click", aoFechar);

  function preencher(conteudo: ConteudoDoPainel, contarDoZero: boolean): void {
    const { item, camada, posicaoDoIndicador, posicaoDoAno, anos, anosSeparados, rotuloDoAno, notaDaSerie } =
      conteudo;
    titulo.textContent = item.nome;
    descricao.textContent = item.descricao;
    anoDosValores.textContent = `Valores de ${rotuloDoAno}`;
    linkDaPagina.hidden = item.endereco === null;
    if (item.endereco !== null) linkDaPagina.href = item.endereco;

    const linhas = select(listaDeValores)
      .selectAll<HTMLDivElement, unknown>("div")
      .data(camada.indicadores)
      .join((entrada) => {
        const linha = entrada.append("div");
        const nome = linha.append("dt");
        nome.append("span");
        nome.append("small");
        linha.append("dd");
        return linha;
      })
      .classed("em-uso", (_, posicao) => posicao === posicaoDoIndicador);
    linhas.select("dt span").text((indicador) => indicador.titulo);
    linhas.select("dt small").text((indicador) => indicador.complemento);
    linhas.select<HTMLElement>("dd").each(function (indicador, posicao) {
      const valor = item.valores[posicao][posicaoDoAno];
      const celula = select(this).interrupt();
      if (valor === null || !contarDoZero) {
        celula.text(formatarValorDoIndicador(indicador.tipo, valor));
        return;
      }
      const valorNoInstante = interpolateNumber(0, valor);
      celula
        .transition()
        .duration(duracaoEmMilissegundos)
        .tween("contagem", () => (instante) => {
          this.textContent = formatarValorDoIndicador(indicador.tipo, valorNoInstante(instante));
        });
    });

    const indicador = camada.indicadores[posicaoDoIndicador];
    const valores = item.valores[posicaoDoIndicador];
    tituloDaSerie.textContent = `${montarNomeDoIndicador(indicador)}, por ano${notaDaSerie}`;
    desenharSerieAnual(
      graficoDaSerie,
      valores,
      anos,
      anosSeparados,
      posicaoDoAno,
      `${montarNomeDoIndicador(indicador)} em ${item.nome}: ` +
        anos
          .map((ano, posicao) => `${ano}: ${formatarValorDoIndicador(indicador.tipo, valores[posicao])}`)
          .join("; "),
    );
  }

  return {
    elemento,
    abrir(conteudo) {
      preencher(conteudo, true);
      elemento.classList.add("aberto");
      elemento.removeAttribute("inert");
    },
    atualizar(conteudo) {
      preencher(conteudo, false);
    },
    fechar() {
      elemento.classList.remove("aberto");
      elemento.setAttribute("inert", "");
    },
  };
}
