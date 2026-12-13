/** Cálculo das marcas do eixo vertical dos gráficos. */

const QUANTIDADE_DESEJADA_DE_INTERVALOS = 4;
const MULTIPLOS_REDONDOS = [1, 2, 2.5, 5, 10];

/**
 * Devolve marcas "redondas" de zero até um valor igual ou maior que o máximo.
 *
 * Exemplo: para o máximo 9,3 devolve [0, 2.5, 5, 7.5, 10]. O eixo sempre começa
 * em zero para que a altura das colunas seja proporcional aos valores.
 */
export function calcularMarcasDoEixo(valorMaximo: number): number[] {
  if (!(valorMaximo > 0)) return [0, 1];
  const intervaloBruto = valorMaximo / QUANTIDADE_DESEJADA_DE_INTERVALOS;
  const ordemDeGrandeza = 10 ** Math.floor(Math.log10(intervaloBruto));
  const multiplo = MULTIPLOS_REDONDOS.find((candidato) => candidato * ordemDeGrandeza >= intervaloBruto) ?? 10;
  const intervalo = multiplo * ordemDeGrandeza;
  const quantidadeDeIntervalos = Math.ceil(valorMaximo / intervalo - 1e-9);
  return Array.from({ length: quantidadeDeIntervalos + 1 }, (_, posicao) => posicao * intervalo);
}
