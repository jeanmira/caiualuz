/**
 * Aviso dos conjuntos elétricos que só aparecem nos dados depois do primeiro
 * ano da série.
 *
 * A página de um município usa os conjuntos de hoje. Quando a distribuidora
 * cria ou redivide conjuntos (vários surgem em 2022), os anos anteriores não
 * têm esses conjuntos, e a série do município cai sem que nada tenha mudado na
 * rede. O aviso diz isso ao lado do gráfico, em vez de deixar a queda sem
 * explicação.
 */
import { juntarComE } from "../formatacao.ts";

interface ConjuntoComSerie {
  nome_do_conjunto: string;
  indicadores_por_ano: readonly { ano: number }[];
}

export interface ConjuntoAntecessor {
  nome_do_conjunto: string;
  /** Último dia com DEC publicado, no formato AAAA-MM-DD. */
  ultimo_dia_com_dados: string;
}

/**
 * Monta a frase do aviso, ou null quando todos os conjuntos existem desde o primeiro ano.
 *
 * Com antecessores (conjuntos extintos que a ANEEL liga ao município), a frase
 * diz que os anos anteriores vêm deles, em vez de dizer que faltam.
 */
export function montarAvisoDosConjuntosNovos(
  conjuntos: readonly ConjuntoComSerie[],
  primeiroAnoDaSerie: number,
  antecessores: readonly ConjuntoAntecessor[] = [],
): string | null {
  const novos = conjuntos
    // Sem nenhum ano de indicador não há primeiro ano a citar.
    .filter((conjunto) => conjunto.indicadores_por_ano.length > 0)
    .map((conjunto) => ({
      nome: conjunto.nome_do_conjunto,
      primeiroAno: Math.min(...conjunto.indicadores_por_ano.map((linha) => linha.ano)),
    }))
    .filter((conjunto) => conjunto.primeiroAno > primeiroAnoDaSerie);
  if (novos.length === 0) return null;
  const trechos = juntarComE(novos.map((conjunto) => `${conjunto.nome} (desde ${conjunto.primeiroAno})`));
  const umSo = novos.length === 1;
  if (antecessores.length > 0) {
    const inicio = umSo
      ? `O conjunto ${trechos} só aparece nos dados da ANEEL a partir desse ano. Antes dele`
      : `Os conjuntos ${trechos} só aparecem nos dados da ANEEL a partir desses anos. Antes deles`;
    const origem =
      antecessores.length === 1
        ? `do conjunto ${descreverAntecessores(antecessores)}, que a ANEEL liga a este município e que deixou`
        : `dos conjuntos ${descreverAntecessores(antecessores)}, que a ANEEL liga a este município e que deixaram`;
    return `${inicio}, os números desta página vêm ${origem} de ter dados publicados.`;
  }
  return umSo
    ? `O conjunto ${trechos} só aparece nos dados da ANEEL a partir desse ano; antes disso, os números desta ` +
        "página não o incluem."
    : `Os conjuntos ${trechos} só aparecem nos dados da ANEEL a partir desses anos; antes disso, os números ` +
        "desta página não os incluem.";
}

function descreverAntecessores(antecessores: readonly ConjuntoAntecessor[]): string {
  return juntarComE(
    antecessores.map(({ nome_do_conjunto, ultimo_dia_com_dados }) => {
      const [ano, mes] = ultimo_dia_com_dados.split("-");
      return `${nome_do_conjunto} (até ${mes}/${ano})`;
    }),
  );
}

export const TEXTO_DA_QUEBRA =
  "entraram conjuntos elétricos novos neste ponto: a série de antes e a de depois não são da mesma rede";

/** Anos em que algum conjunto da página começa a ter dados, depois do primeiro ano da série. */
export function listarAnosDeQuebra(conjuntos: readonly ConjuntoComSerie[], primeiroAnoDaSerie: number): string[] {
  const inicios = conjuntos
    .filter((conjunto) => conjunto.indicadores_por_ano.length > 0)
    .map((conjunto) => Math.min(...conjunto.indicadores_por_ano.map((linha) => linha.ano)));
  return [...new Set(inicios.filter((ano) => ano > primeiroAnoDaSerie))].map(String);
}
