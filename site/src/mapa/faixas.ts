/**
 * Divisão dos valores de um indicador em faixas, cada uma com uma cor no mapa.
 *
 * As faixas são as mesmas em todos os anos: assim a cor de um município só
 * muda de um ano para outro quando o valor dele muda de faixa.
 */
import { scaleQuantile, scaleThreshold } from "d3-scale";

export type ValorOuAusente = number | null;

/**
 * Calcula os limites que separam as faixas, de modo que cada faixa receba
 * aproximadamente a mesma quantidade de valores.
 *
 * Os limites são arredondados para um múltiplo de ``passo``, para a legenda
 * mostrar números fáceis de ler, e nunca se repetem.
 */
export function calcularLimitesDasFaixas(
  valores: ValorOuAusente[],
  quantidadeDeFaixas: number,
  passo: number,
): number[] {
  const valoresPresentes = valores.filter((valor): valor is number => valor !== null);
  const posicoesDasFaixas = Array.from({ length: quantidadeDeFaixas }, (_, posicao) => posicao);
  const quantis = scaleQuantile<number>().domain(valoresPresentes).range(posicoesDasFaixas).quantiles();

  const limites: number[] = [];
  for (const quantil of quantis) {
    const arredondado = Math.round(quantil / passo) * passo;
    const anterior = limites.at(-1);
    // Com muitos valores iguais, dois quantis podem arredondar para o mesmo número.
    limites.push(anterior !== undefined && arredondado <= anterior ? anterior + passo : arredondado);
  }
  return limites;
}

/** Devolve uma função que diz em que faixa cai um valor (0 é a faixa mais baixa). */
export function criarEscalaDeFaixas(limites: number[]): (valor: ValorOuAusente) => number | null {
  const posicoesDasFaixas = Array.from({ length: limites.length + 1 }, (_, posicao) => posicao);
  const escala = scaleThreshold<number, number>().domain(limites).range(posicoesDasFaixas);
  return (valor) => (valor === null ? null : escala(valor));
}

export function encontrarFaixa(valor: ValorOuAusente, limites: number[]): number | null {
  return criarEscalaDeFaixas(limites)(valor);
}
