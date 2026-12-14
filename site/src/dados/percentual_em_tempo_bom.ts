/**
 * Parcela das interrupções que começaram em dia de tempo bom.
 *
 * Os dias sem dado meteorológico ficam fora da conta, como no pipeline
 * (caiualuz.metricas.clima.calcular_percentual_em_tempo_bom) e na metodologia:
 * não se sabe em qual das duas categorias cairiam. Uma regra só para todas as
 * telas evita que o mesmo município mostre dois percentuais diferentes.
 */
import type { TipoDeDia } from "./tipos.ts";

interface InterrupcoesDoTipoDeDia {
  tipo_de_dia: TipoDeDia;
  interrupcoes: number;
}

/** Devolve a parcela entre 0 e 1, ou null quando não há interrupção em dia com medição. */
export function calcularParcelaEmTempoBom(resumo: readonly InterrupcoesDoTipoDeDia[]): number | null {
  const somar = (tipo: TipoDeDia) =>
    resumo.filter((linha) => linha.tipo_de_dia === tipo).reduce((soma, linha) => soma + linha.interrupcoes, 0);
  const emTempoBom = somar("tempo_bom");
  const classificadas = emTempoBom + somar("clima_severo");
  return classificadas > 0 ? emTempoBom / classificadas : null;
}
