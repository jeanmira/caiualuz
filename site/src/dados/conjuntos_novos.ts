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

/** Monta a frase do aviso, ou null quando todos os conjuntos existem desde o primeiro ano. */
export function montarAvisoDosConjuntosNovos(
  conjuntos: readonly ConjuntoComSerie[],
  primeiroAnoDaSerie: number,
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
  return novos.length === 1
    ? `O conjunto ${trechos} só aparece nos dados da ANEEL a partir desse ano; antes disso, os números desta ` +
        "página não o incluem."
    : `Os conjuntos ${trechos} só aparecem nos dados da ANEEL a partir desses anos; antes disso, os números ` +
        "desta página não os incluem.";
}
