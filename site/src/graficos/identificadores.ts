/**
 * Identificadores únicos para elementos de SVG (como padrões de hachura) que
 * se repetem várias vezes na mesma página. O contador vive enquanto o site é
 * construído, então cada gráfico recebe um número diferente.
 */
let ultimoNumero = 0;

export function criarIdentificador(prefixo: string): string {
  ultimoNumero += 1;
  return `${prefixo}-${ultimoNumero}`;
}
