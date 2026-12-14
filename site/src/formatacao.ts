/** Formatação de números, datas e durações no padrão brasileiro. */

const LOCALIDADE = "pt-BR";
const MINUTOS_POR_HORA = 60;
const UM_MILHAO = 1_000_000;
const UM_MILHAR = 1_000;

export const TEXTO_PARA_VALOR_AUSENTE = "sem dado";

export function formatarNumero(valor: number | null, casasDecimais = 2): string {
  if (valor === null) return TEXTO_PARA_VALOR_AUSENTE;
  return valor.toLocaleString(LOCALIDADE, {
    minimumFractionDigits: casasDecimais,
    maximumFractionDigits: casasDecimais,
  });
}

export function formatarInteiro(valor: number | null): string {
  return formatarNumero(valor, 0);
}

export function formatarReais(valor: number | null): string {
  if (valor === null) return TEXTO_PARA_VALOR_AUSENTE;
  return valor.toLocaleString(LOCALIDADE, { style: "currency", currency: "BRL" });
}

/** Encurta números grandes para caberem em eixos e rótulos: 64,6 mi; 7,5 mil. */
export function formatarNumeroCompacto(valor: number): string {
  if (Math.abs(valor) >= UM_MILHAO) return `${formatarNumeroSemZerosFinais(valor / UM_MILHAO)} mi`;
  if (Math.abs(valor) >= UM_MILHAR) return `${formatarNumeroSemZerosFinais(valor / UM_MILHAR)} mil`;
  return formatarNumeroSemZerosFinais(valor);
}

function formatarNumeroSemZerosFinais(valor: number): string {
  return valor.toLocaleString(LOCALIDADE, { maximumFractionDigits: 1 });
}

/**
 * Regra única de arredondamento das grandezas da comparação com o clima. Os
 * dados guardam quatro casas; o arredondamento acontece só aqui, na exibição,
 * para o mesmo valor nunca aparecer com casas diferentes em lugares diferentes.
 */
export const CASAS_DECIMAIS = { razao: 1, percentual: 0, interrupcoesPorDia: 1 } as const;

/** Razão entre interrupções por dia em clima severo e em tempo bom: 3,7159 vira "3,7". */
export function formatarRazao(valor: number | null): string {
  return formatarNumero(valor, CASAS_DECIMAIS.razao);
}

/** Percentual já na escala de 0 a 100: 79,85 vira "80%". */
export function formatarPercentualDeZeroACem(valor: number | null): string {
  if (valor === null) return TEXTO_PARA_VALOR_AUSENTE;
  return `${formatarNumero(valor, CASAS_DECIMAIS.percentual)}%`;
}

export function formatarInterrupcoesPorDia(valor: number | null): string {
  return formatarNumero(valor, CASAS_DECIMAIS.interrupcoesPorDia);
}

/** Converte a razão apurado/limite em percentual: 0,75 vira "75%". */
export function formatarPercentual(razao: number | null): string {
  if (razao === null) return TEXTO_PARA_VALOR_AUSENTE;
  return formatarPercentualDeZeroACem(razao * 100);
}

/** Converte "2026-12-05" em "05/12/2026" sem passar por fuso horário. */
export function formatarData(dataNoFormatoIso: string | null): string {
  if (!dataNoFormatoIso) return TEXTO_PARA_VALOR_AUSENTE;
  const [ano, mes, dia] = dataNoFormatoIso.slice(0, 10).split("-");
  return `${dia}/${mes}/${ano}`;
}

/** Converte minutos em texto: 149 vira "2 h 29 min". */
export function formatarDuracao(minutos: number | null): string {
  if (minutos === null) return TEXTO_PARA_VALOR_AUSENTE;
  const minutosArredondados = Math.round(minutos);
  const horas = Math.floor(minutosArredondados / MINUTOS_POR_HORA);
  const minutosRestantes = minutosArredondados % MINUTOS_POR_HORA;
  if (horas === 0) return `${minutosRestantes} min`;
  return `${horas} h ${String(minutosRestantes).padStart(2, "0")} min`;
}

export function converterMinutosEmHoras(minutos: number | null): number {
  return (minutos ?? 0) / MINUTOS_POR_HORA;
}

/** Junta itens de uma lista em português: "a", "a e b", "a, b e c". */
export function juntarComE(partes: readonly string[]): string {
  return partes.length <= 1 ? partes.join("") : `${partes.slice(0, -1).join(", ")} e ${partes.at(-1)}`;
}
