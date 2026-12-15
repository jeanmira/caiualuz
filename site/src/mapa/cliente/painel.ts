/** Painel com o resumo da forma selecionada: lateral no computador, gaveta no celular. */
import { interpolateNumber } from "d3-interpolate";
import { select } from "d3-selection";
import "d3-transition";

import { montarNomeDoIndicador, montarNotaDoIndicadorNoAno } from "../descricao.ts";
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
  const partes = buscarPartesDoPainel(elemento);
  partes.botaoDeFechar.addEventListener("click", aoFechar);

  function preencher(conteudo: ConteudoDoPainel, contarDoZero: boolean): void {
    const { item, rotuloDoAno } = conteudo;
    partes.titulo.textContent = item.nome;
    partes.descricao.textContent = item.descricao;
    partes.anoDosValores.textContent = `Valores de ${rotuloDoAno}`;
    partes.linkDaPagina.hidden = item.endereco === null;
    if (item.endereco !== null) partes.linkDaPagina.href = item.endereco;
    preencherValores(partes.listaDeValores, conteudo, contarDoZero ? duracaoEmMilissegundos : null);
    preencherSerie(partes, conteudo);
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

function buscarPartesDoPainel(elemento: HTMLElement) {
  const buscar = <Tipo extends Element>(seletor: string): Tipo => {
    const encontrado = elemento.querySelector<Tipo>(seletor);
    if (!encontrado) throw new Error(`O painel do mapa não tem o elemento ${seletor}.`);
    return encontrado;
  };
  return {
    titulo: buscar<HTMLElement>("[data-nome]"),
    descricao: buscar<HTMLElement>("[data-descricao]"),
    anoDosValores: buscar<HTMLElement>("[data-ano-do-painel]"),
    listaDeValores: buscar<HTMLElement>("[data-valores]"),
    tituloDaSerie: buscar<HTMLElement>("[data-titulo-da-serie]"),
    graficoDaSerie: buscar<SVGSVGElement>("[data-serie]"),
    linkDaPagina: buscar<HTMLAnchorElement>("[data-pagina]"),
    botaoDeFechar: buscar<HTMLButtonElement>("[data-fechar]"),
  };
}

/**
 * Uma linha por indicador, com o do mapa em destaque. Com uma duração, cada
 * número conta do zero até o valor; com null (ou sem valor), aparece direto.
 */
function preencherValores(listaDeValores: HTMLElement, conteudo: ConteudoDoPainel, duracaoDaContagem: number | null): void {
  const { item, camada, posicaoDoIndicador, posicaoDoAno, anos } = conteudo;
  const linhas = select(listaDeValores)
    .selectAll<HTMLDivElement, unknown>("div")
    .data(camada.indicadores)
    .join((entrada) => {
      const linha = entrada.append("div");
      const nome = linha.append("dt");
      nome.append("span");
      nome.append("small");
      nome.append("small").attr("data-nota-do-ano", "");
      linha.append("dd");
      return linha;
    })
    .classed("em-uso", (_, posicao) => posicao === posicaoDoIndicador);
  linhas.select("dt span").text((indicador) => indicador.titulo);
  linhas.select("dt small").text((indicador) => indicador.complemento);
  linhas
    .select("[data-nota-do-ano]")
    .text((indicador, posicao) =>
      item.valores[posicao][posicaoDoAno] === null
        ? (indicador.motivoDoSemDado ?? "")
        : (montarNotaDoIndicadorNoAno(indicador, anos[posicaoDoAno]) ?? ""),
    );
  linhas.select<HTMLElement>("dd").each(function (indicador, posicao) {
    const valor = item.valores[posicao][posicaoDoAno];
    const celula = select(this).interrupt();
    if (valor === null || duracaoDaContagem === null) {
      celula.text(formatarValorDoIndicador(indicador.tipo, valor));
      return;
    }
    const valorNoInstante = interpolateNumber(0, valor);
    celula
      .transition()
      .duration(duracaoDaContagem)
      .tween("contagem", () => (instante) => {
        this.textContent = formatarValorDoIndicador(indicador.tipo, valorNoInstante(instante));
      });
  });
}

function preencherSerie(
  partes: { tituloDaSerie: HTMLElement; graficoDaSerie: SVGSVGElement },
  { item, camada, posicaoDoIndicador, posicaoDoAno, anos, anosSeparados, notaDaSerie }: ConteudoDoPainel,
): void {
  const indicador = camada.indicadores[posicaoDoIndicador];
  const valores = item.valores[posicaoDoIndicador];
  // A série tem todos os anos: o aviso de um deles vem em notaDaSerie, e não no nome.
  const nomeDoIndicador = montarNomeDoIndicador(indicador, null);
  partes.tituloDaSerie.textContent = `${nomeDoIndicador}, por ano${notaDaSerie}`;
  const valoresPorAno = anos.map((ano, posicao) => `${ano}: ${formatarValorDoIndicador(indicador.tipo, valores[posicao])}`);
  desenharSerieAnual(partes.graficoDaSerie, {
    valores,
    anos,
    anosSeparados,
    posicaoDoAno,
    descricao: `${nomeDoIndicador} em ${item.nome}: ${valoresPorAno.join("; ")}`,
  });
}
