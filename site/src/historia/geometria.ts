/**
 * Contas de geometria do mapa da história: a caixa que envolve uma forma e o
 * zoom que leva essa caixa ao centro da tela. Servem à construção do site e ao
 * navegador, sem depender do D3 nem do GSAP.
 */

export interface Caixa {
  x: number;
  y: number;
  largura: number;
  altura: number;
}

export interface Tela {
  largura: number;
  altura: number;
}

export interface Enquadramento {
  escala: number;
  deslocamentoHorizontal: number;
  deslocamentoVertical: number;
}

export interface OpcoesDoEnquadramento {
  /** Fração da tela deixada livre de cada lado (0,1 = 10%). */
  margem: number;
  /** Teto da ampliação, para que formas pequenas não fiquem borradas. */
  escalaMaxima: number;
}

// Os desenhos do d3-geo usam só comandos absolutos (M, L, Z) com pares
// "x,y": basta ler os números dois a dois.
const NUMERO = /-?\d+(?:\.\d+)?/g;

export function calcularCaixaDoDesenho(desenho: string): Caixa {
  const numeros = (desenho.match(NUMERO) ?? []).map(Number);
  const horizontais = numeros.filter((_, posicao) => posicao % 2 === 0);
  const verticais = numeros.filter((_, posicao) => posicao % 2 === 1);
  const x = Math.min(...horizontais);
  const y = Math.min(...verticais);
  return { x, y, largura: Math.max(...horizontais) - x, altura: Math.max(...verticais) - y };
}

/** Escala e deslocamento que centralizam a caixa na tela, com margem. */
export function calcularEnquadramento(
  caixa: Caixa,
  tela: Tela,
  opcoes: OpcoesDoEnquadramento,
): Enquadramento {
  const areaUtil = 1 - 2 * opcoes.margem;
  const escala = Math.min(
    opcoes.escalaMaxima,
    (tela.largura * areaUtil) / caixa.largura,
    (tela.altura * areaUtil) / caixa.altura,
  );
  return {
    escala,
    deslocamentoHorizontal: tela.largura / 2 - escala * (caixa.x + caixa.largura / 2),
    deslocamentoVertical: tela.altura / 2 - escala * (caixa.y + caixa.altura / 2),
  };
}
