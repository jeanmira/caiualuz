/** Textos que descrevem um item do mapa: usados no HTML pronto e nas atualizações do navegador. */
import { formatarValorDoIndicador } from "./indicadores.ts";
import type { ChaveDaCamada } from "./indicadores.ts";
import type { DadosDoMapa, IndicadorDoMapa, ItemDoMapa } from "./tipos.ts";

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

/** Nome completo do indicador, como aparece na legenda: "Interrupções por mil unidades consumidoras". */
export function montarNomeDoIndicador(indicador: IndicadorDoMapa): string {
  return `${indicador.titulo}, ${indicador.complemento}`;
}

/** Rótulo lido pelos leitores de tela em cada forma do mapa. */
export function montarRotuloAcessivel(
  item: ItemDoMapa,
  indicador: IndicadorDoMapa,
  posicaoDoIndicador: number,
  posicaoDoAno: number,
  rotuloDoAno: string,
): string {
  const valor = formatarValorDoItem(item, indicador, posicaoDoIndicador, posicaoDoAno);
  return `${item.nome}: ${valor}. ${montarNomeDoIndicador(indicador)}, em ${rotuloDoAno}.`;
}
