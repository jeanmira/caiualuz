/** Atualiza o que muda quando a pessoa troca de camada, de indicador ou de ano. */
import { select } from "d3-selection";

import { formatarValorDoItem, montarNomeDoIndicador, montarRotuloAcessivel } from "../descricao.ts";
import { criarEscalaDeFaixas } from "../faixas.ts";
import type { CamadaDoMapa, FormaDoConjunto, IndicadorDoMapa, ItemDoMapa } from "../tipos.ts";

const CLASSE_SEM_DADO = "sem-dado";
const PREFIXO_DA_CLASSE_DE_FAIXA = "faixa-";
const ESPACO_DE_NOMES_DO_SVG = "http://www.w3.org/2000/svg";

export interface Recorte {
  camada: CamadaDoMapa;
  itemPorChave: Map<string, ItemDoMapa>;
  posicaoDoIndicador: number;
  posicaoDoAno: number;
  ano: number;
  rotuloDoAno: string;
}

/** Troca a classe de cor e o rótulo de cada forma; a transição da cor fica por conta do CSS. */
export function pintarFormas(grupo: SVGGElement, recorte: Recorte): void {
  const { camada, itemPorChave, posicaoDoIndicador, posicaoDoAno, ano, rotuloDoAno } = recorte;
  const indicador = camada.indicadores[posicaoDoIndicador];
  const encontrarFaixa = criarEscalaDeFaixas(indicador.limites);
  for (const forma of grupo.querySelectorAll<SVGElement>("[data-chave]")) {
    const item = itemPorChave.get(forma.dataset.chave ?? "");
    if (!item) continue;
    const faixa = encontrarFaixa(item.valores[posicaoDoIndicador][posicaoDoAno]);
    for (const classe of [...forma.classList]) {
      if (classe === CLASSE_SEM_DADO || classe.startsWith(PREFIXO_DA_CLASSE_DE_FAIXA)) {
        forma.classList.remove(classe);
      }
    }
    forma.classList.add(faixa === null ? CLASSE_SEM_DADO : `${PREFIXO_DA_CLASSE_DE_FAIXA}${faixa}`);
    forma.setAttribute(
      "aria-label",
      montarRotuloAcessivel(item, indicador, posicaoDoIndicador, { posicao: posicaoDoAno, ano, rotulo: rotuloDoAno }),
    );
  }
}

/** Cria as formas dos conjuntos elétricos, que não vêm no HTML da página. */
export function desenharFormasDosConjuntos(
  grupo: SVGGElement,
  formas: FormaDoConjunto[],
  itemPorChave: Map<string, ItemDoMapa>,
): void {
  for (const forma of formas) {
    const item = itemPorChave.get(forma.chave);
    if (!item) continue;
    const link = document.createElementNS(ESPACO_DE_NOMES_DO_SVG, "a");
    link.setAttribute("class", "forma");
    link.dataset.chave = forma.chave;
    // Sem página de destino, a forma ainda precisa ser alcançável pelo teclado.
    if (item.endereco === null) link.setAttribute("tabindex", "0");
    else link.setAttribute("href", item.endereco);
    const contorno = document.createElementNS(ESPACO_DE_NOMES_DO_SVG, "path");
    contorno.setAttribute("d", forma.desenho);
    link.append(contorno);
    grupo.append(link);
  }
}

export function atualizarLegenda(
  legenda: HTMLElement,
  indicador: IndicadorDoMapa,
  ano: number,
  rotuloDoAno: string,
): void {
  const titulo = legenda.querySelector("[data-titulo-da-legenda]");
  if (titulo) titulo.textContent = `${montarNomeDoIndicador(indicador, ano)}, em ${rotuloDoAno}`;
  legenda.querySelectorAll("[data-rotulo-da-faixa]").forEach((rotulo, posicao) => {
    rotulo.textContent = indicador.rotulos[posicao];
  });
}

export function atualizarBotoesDosIndicadores(
  grupo: HTMLElement,
  indicadores: IndicadorDoMapa[],
  posicaoDoIndicador: number,
): void {
  const botoes = select(grupo)
    .selectAll<HTMLButtonElement, unknown>("button")
    .data(indicadores)
    .join((entrada) => {
      const botao = entrada.append("button").attr("type", "button");
      botao.append("strong");
      botao.append("span");
      return botao;
    })
    .attr("data-indicador", (_, posicao) => posicao)
    .attr("aria-pressed", (_, posicao) => String(posicao === posicaoDoIndicador));
  botoes.select("strong").text((indicador) => indicador.titulo);
  botoes.select("span").text((indicador) => indicador.complemento);
}

/** Reescreve a tabela abaixo do mapa com os valores do ano e da camada em uso. */
export function preencherTabela(tabela: HTMLTableElement, recorte: Recorte, nomeDaColuna: string): void {
  const { camada, posicaoDoAno, ano, rotuloDoAno } = recorte;
  const legendaDaTabela = tabela.querySelector("caption");
  if (legendaDaTabela) legendaDaTabela.textContent = `Valores de ${rotuloDoAno}`;

  select(tabela)
    .select("thead tr")
    .selectAll("th")
    .data([nomeDaColuna, ...camada.indicadores.map((indicador) => montarNomeDoIndicador(indicador, ano))])
    .join("th")
    .attr("scope", "col")
    .text((cabecalho) => cabecalho);

  const linhas = select(tabela)
    .select("tbody")
    .selectAll<HTMLTableRowElement, ItemDoMapa | undefined>("tr")
    // As linhas que vieram no HTML não têm dado associado: saem na primeira
    // atualização e dão lugar às linhas criadas aqui.
    .data(camada.itens, (item) => item?.chave ?? "")
    .join((entrada) => {
      const linha = entrada.append("tr");
      linha.append("th").attr("scope", "row").append("a");
      return linha;
    });
  linhas
    .select("a")
    .attr("href", (item) => item.endereco)
    .text((item) => item.nome);
  linhas
    .selectAll("td")
    .data((item) =>
      camada.indicadores.map((indicador, posicao) =>
        formatarValorDoItem(item, indicador, posicao, posicaoDoAno),
      ),
    )
    .join("td")
    .text((valor) => valor);
}
