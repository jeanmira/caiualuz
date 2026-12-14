/**
 * Regras dos contadores: um número escrito no HTML (por exemplo "6,79 h" ou
 * "3.458.029") sobe de zero até ele, sempre no mesmo formato. O HTML já traz
 * o valor final, que é o que aparece sem JavaScript ou com movimento reduzido.
 */

export interface PartesDoNumero {
  antes: string;
  numero: number;
  casasDecimais: number;
  depois: string;
}

// Número no formato brasileiro: pontos de milhar opcionais e vírgula decimal.
const NUMERO_BRASILEIRO = /(-?\d{1,3}(?:\.\d{3})+|-?\d+)(?:,(\d+))?/;

export function separarNumeroDoTexto(texto: string): PartesDoNumero | null {
  const encontrado = NUMERO_BRASILEIRO.exec(texto);
  if (!encontrado) return null;
  const [trechoInteiro, parteInteira, parteDecimal = ""] = encontrado;
  return {
    antes: texto.slice(0, encontrado.index),
    numero: Number(`${parteInteira.replaceAll(".", "")}.${parteDecimal || "0"}`),
    casasDecimais: parteDecimal.length,
    depois: texto.slice(encontrado.index + trechoInteiro.length),
  };
}

export function escreverValorDoContador(partes: PartesDoNumero, valor: number): string {
  const numeroFormatado = valor.toLocaleString("pt-BR", {
    minimumFractionDigits: partes.casasDecimais,
    maximumFractionDigits: partes.casasDecimais,
  });
  return `${partes.antes}${numeroFormatado}${partes.depois}`;
}
