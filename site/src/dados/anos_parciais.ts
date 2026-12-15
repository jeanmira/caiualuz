/**
 * Regras do ano parcial e do formato novo do arquivo de interrupções.
 *
 * Em 2026 a ANEEL passou a disponibilizar as interrupções num arquivo de formato
 * novo, com outras colunas (entre elas o município de cada ocorrência) e outra
 * forma de registrar cada interrupção. Os números desse formato não são
 * comparáveis aos dos anos anteriores: o site os mostra separados, com aviso,
 * e nunca os junta numa comparação, soma ou média entre anos.
 *
 * Os indicadores DEC e FEC vêm de outro arquivo, que não mudou de formato: o
 * ano corrente deles é só parcial.
 */
import { formatarData } from "../formatacao.ts";

export const PRIMEIRO_ANO_DO_FORMATO_NOVO = 2026;

export const AVISO_DO_FORMATO_NOVO = "ano parcial, formato novo da ANEEL, não comparável aos anteriores";

export const AVISO_DO_ANO_PARCIAL = "ano parcial";
/**
 * As análises de clima juntam anos; por isso param no último ano do formato
 * antigo do arquivo de interrupções (o pipeline corta em 31/12 desse ano).
 */
export const AVISO_DO_PERIODO_DO_CLIMA =
  `As interrupções de ${PRIMEIRO_ANO_DO_FORMATO_NOVO} em diante ficam fora desta comparação: o arquivo mudou ` +
  "de formato e de forma de registrar, e a quantidade não é comparável à dos anos anteriores.";

export function ehAnoDoFormatoNovo(ano: number): boolean {
  return ano >= PRIMEIRO_ANO_DO_FORMATO_NOVO;
}

/** Acompanha os números de clima dos anos que ficam fora da comparação entre tempo bom e clima severo. */
export const AVISO_DE_FORA_DA_ANALISE_DE_CLIMA = "fora da análise de clima";

/** Aviso que acompanha um ano das séries de interrupções; nulo para os anos comparáveis. */
export function montarAvisoDoAnoDasInterrupcoes(ano: number, ultimoDiaComDados: string): string | null {
  if (!ehAnoDoFormatoNovo(ano)) return null;
  return `${AVISO_DO_FORMATO_NOVO} (dados até ${formatarData(ultimoDiaComDados)})`;
}

/** Ano escrito numa tabela de interrupções, com o aviso quando ele é do formato novo. */
export function escreverAnoDasInterrupcoes(ano: number): string {
  return ehAnoDoFormatoNovo(ano) ? `${ano} (${AVISO_DO_FORMATO_NOVO})` : String(ano);
}

/** Ano escrito numa tabela de clima: o do formato novo aparece, mas não entra na análise. */
export function escreverAnoDaAnaliseDeClima(ano: number): string {
  return ehAnoDoFormatoNovo(ano)
    ? `${ano} (${AVISO_DO_FORMATO_NOVO}; ${AVISO_DE_FORA_DA_ANALISE_DE_CLIMA})`
    : String(ano);
}

export interface PontoSeparado {
  posicao: number;
  valor: number;
}

/**
 * Divide uma série anual de interrupções: os anos comparáveis seguem numa
 * linha só; os do formato novo viram pontos à parte, que não se ligam à linha.
 */
export function separarSerieDoFormatoNovo(
  anos: number[],
  valores: (number | null)[],
): { comparaveis: (number | null)[]; separados: PontoSeparado[] } {
  const comparaveis = valores.map((valor, posicao) => (ehAnoDoFormatoNovo(anos[posicao]) ? null : valor));
  const separados = valores.flatMap((valor, posicao) =>
    ehAnoDoFormatoNovo(anos[posicao]) && valor !== null ? [{ posicao, valor }] : [],
  );
  return { comparaveis, separados };
}
