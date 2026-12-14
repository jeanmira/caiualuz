/**
 * Regras da linha do tempo contada pela rolagem: qual ano mostrar em cada
 * ponto do passo e como as faixas de cor de cada ano viajam no HTML.
 */

const MARCA_DE_SEM_DADO = "-";

/**
 * Divide o passo em partes iguais, uma por ano. O progresso vem do
 * ScrollTrigger, de 0 (início do passo) a 1 (fim).
 */
export function escolherPosicaoDoAno(progresso: number, quantidadeDeAnos: number): number {
  if (quantidadeDeAnos <= 0) return 0;
  const posicao = Math.floor(progresso * quantidadeDeAnos);
  return Math.min(quantidadeDeAnos - 1, Math.max(0, posicao));
}

/**
 * Escreve as faixas de cor de um município, ano a ano, em um atributo curto
 * do HTML: assim a linha do tempo da história não precisa baixar dados.
 */
export function escreverFaixasDeCadaAno(faixas: (number | null)[]): string {
  return faixas.map((faixa) => (faixa === null ? MARCA_DE_SEM_DADO : String(faixa))).join(" ");
}

export function lerFaixasDeCadaAno(texto: string): (number | null)[] {
  if (texto.trim() === "") return [];
  return texto.split(" ").map((parte) => (parte === MARCA_DE_SEM_DADO ? null : Number(parte)));
}

/**
 * Separa o progresso contínuo da rolagem nos dois anos vizinhos e na fração
 * entre eles. Fora do intervalo, o progresso fica preso ao primeiro ou ao
 * último ano.
 */
export interface ProgressoSeparado {
  anterior: number;
  seguinte: number;
  /** Quanto já se andou do ano anterior para o seguinte, de 0 a 1. */
  fracao: number;
  /** Ano mais próximo, que é o escrito ao lado do mapa (0,5 arredonda para o seguinte). */
  maisProximo: number;
}

export function separarProgresso(progresso: number, quantidadeDeAnos: number): ProgressoSeparado {
  const ultimo = Math.max(0, quantidadeDeAnos - 1);
  const limitado = Math.min(ultimo, Math.max(0, progresso));
  const anterior = Math.floor(limitado);
  return {
    anterior,
    seguinte: Math.min(ultimo, anterior + 1),
    fracao: limitado - anterior,
    maisProximo: Math.round(limitado),
  };
}
