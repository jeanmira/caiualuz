/**
 * Cores das faixas do mapa, tiradas das escalas sequenciais do d3-scale-chromatic.
 *
 * No tema claro, valores maiores ficam mais escuros (escala YlOrRd, do amarelo
 * ao vermelho). No tema escuro é o contrário: valores maiores ficam mais
 * claros (escala Inferno), para se destacarem do fundo. Nas duas a luminosidade
 * muda de forma contínua, o que mantém as faixas distinguíveis para quem tem
 * daltonismo.
 */
import { interpolateInferno, interpolateYlOrRd } from "d3-scale-chromatic";

// Trechos das escalas usados em cada tema. O começo do YlOrRd é quase branco e
// o começo do Inferno é quase preto: sumiriam contra o fundo da página.
const TRECHO_NO_TEMA_CLARO = { inicio: 0.12, fim: 1 };
const TRECHO_NO_TEMA_ESCURO = { inicio: 0.22, fim: 0.98 };

export interface CoresDasFaixas {
  claro: string[];
  escuro: string[];
}

export function montarCoresDasFaixas(quantidadeDeFaixas: number): CoresDasFaixas {
  return {
    claro: amostrarEscala(interpolateYlOrRd, TRECHO_NO_TEMA_CLARO, quantidadeDeFaixas),
    escuro: amostrarEscala(interpolateInferno, TRECHO_NO_TEMA_ESCURO, quantidadeDeFaixas),
  };
}

function amostrarEscala(
  escala: (posicao: number) => string,
  trecho: { inicio: number; fim: number },
  quantidade: number,
): string[] {
  return Array.from({ length: quantidade }, (_, posicao) => {
    const fracao = posicao / (quantidade - 1);
    return converterParaHexadecimal(escala(trecho.inicio + fracao * (trecho.fim - trecho.inicio)));
  });
}

/** As escalas devolvem ora "rgb(r, g, b)", ora "#rrggbb"; o CSS gerado usa sempre a segunda forma. */
function converterParaHexadecimal(cor: string): string {
  if (cor.startsWith("#")) return cor;
  const componentes = cor.match(/\d+/g) ?? [];
  return `#${componentes.map((componente) => Number(componente).toString(16).padStart(2, "0")).join("")}`;
}

/** Luminância relativa de uma cor "#rrggbb", de 0 (preto) a 1 (branco), como definida na WCAG. */
export function calcularLuminancia(corHexadecimal: string): number {
  const [vermelho, verde, azul] = [1, 3, 5].map((inicio) => {
    const componente = Number.parseInt(corHexadecimal.slice(inicio, inicio + 2), 16) / 255;
    return componente <= 0.03928 ? componente / 12.92 : ((componente + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * vermelho + 0.7152 * verde + 0.0722 * azul;
}
