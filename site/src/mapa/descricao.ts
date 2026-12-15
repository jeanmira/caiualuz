/** Textos que descrevem um item do mapa: usados no HTML pronto e nas atualizações do navegador. */
import { ehAnoDoFormatoNovo } from "../dados/anos_parciais.ts";
import { formatarValorDoIndicador } from "./indicadores.ts";
import type { ChaveDaCamada } from "./indicadores.ts";
import type { DadosDoMapa, IndicadorDoMapa, ItemDoMapa, ValorDoMapa } from "./tipos.ts";

/** O ano com o aviso de ano parcial quando for o caso; só o número para os demais. */
export function montarRotuloDoAno(
  dados: DadosDoMapa,
  posicaoDoAno: number,
  camada: ChaveDaCamada = "municipios",
): string {
  const ano = dados.anos[posicaoDoAno];
  if (!dados.anosIncompletos.includes(ano)) return String(ano);
  const aviso = camada === "municipios" ? dados.avisoDeAnoIncompleto : dados.avisoDoAnoParcialDosConjuntos;
  return `${ano} (${aviso})`;
}

export function formatarValorDoItem(
  item: ItemDoMapa,
  indicador: IndicadorDoMapa,
  posicaoDoIndicador: number,
  posicaoDoAno: number,
): string {
  return formatarValorDoIndicador(indicador.tipo, item.valores[posicaoDoIndicador][posicaoDoAno]);
}

/** Aviso próprio do indicador naquele ano, ou null quando o número vale sem ressalva. */
export function montarNotaDoIndicadorNoAno(indicador: IndicadorDoMapa, ano: number): string | null {
  return ehAnoDoFormatoNovo(ano) ? (indicador.notaDoFormatoNovo ?? null) : null;
}

/**
 * Nome completo do indicador, como aparece na legenda: "Interrupções, por mil
 * unidades consumidoras", com o aviso próprio do ano entre parênteses quando
 * houver. Com `ano` nulo (uma série de vários anos), vai só o nome.
 */
export function montarNomeDoIndicador(indicador: IndicadorDoMapa, ano: number | null): string {
  const nome = `${indicador.titulo}, ${indicador.complemento}`;
  const nota = ano === null ? null : montarNotaDoIndicadorNoAno(indicador, ano);
  return nota === null ? nome : `${nome} (${nota})`;
}

/** Motivo de um valor ausente, entre parênteses, quando o indicador tem um; vazio nos outros casos. */
export function montarMotivoDoSemDado(indicador: IndicadorDoMapa, valor: ValorDoMapa): string {
  return valor === null && indicador.motivoDoSemDado ? ` (${indicador.motivoDoSemDado})` : "";
}

/** Ano que o mapa mostra: a posição na lista de anos, o número e o texto com os avisos. */
export interface AnoMostrado {
  posicao: number;
  ano: number;
  rotulo: string;
}

/** Rótulo lido pelos leitores de tela em cada forma do mapa. */
export function montarRotuloAcessivel(
  item: ItemDoMapa,
  indicador: IndicadorDoMapa,
  posicaoDoIndicador: number,
  anoMostrado: AnoMostrado,
): string {
  const valor = formatarValorDoItem(item, indicador, posicaoDoIndicador, anoMostrado.posicao);
  const motivo = montarMotivoDoSemDado(indicador, item.valores[posicaoDoIndicador][anoMostrado.posicao]);
  return `${item.nome}: ${valor}${motivo}. ${montarNomeDoIndicador(indicador, anoMostrado.ano)}, em ${anoMostrado.rotulo}.`;
}
