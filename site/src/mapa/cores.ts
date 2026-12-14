/**
 * Cores do site tiradas da escala Inferno, do d3-scale-chromatic.
 *
 * A Inferno vai do quase preto ao amarelo claro com luminosidade sempre
 * crescendo e foi desenhada para ser perceptualmente uniforme e legível com
 * daltonismo (Smith e van der Walt, 2015, a família da viridis). Ela também
 * conta a ideia do site: do escuro à luz. Nenhuma cor é escrita à mão: todas
 * saem de uma posição da escala.
 */
import { interpolateInferno } from "d3-scale-chromatic";

// O mapa fica sempre sobre o fundo escuro da página inicial. O começo da
// Inferno é quase preto e sumiria contra esse fundo; o fim é quase branco.
const TRECHO_DO_MAPA = { inicio: 0.24, fim: 0.98 };

/** Fundo da página inicial, onde o mapa aparece: o tom mais escuro da escala. */
export const COR_DO_FUNDO_DO_MAPA = converterParaHexadecimal(interpolateInferno(0.02));

/**
 * Acento único do site: o extremo claro da escala, a "luz". Sempre vem junto de
 * outro sinal (contorno, hachura ou rótulo), nunca sozinho.
 */
export const COR_DA_LUZ = converterParaHexadecimal(interpolateInferno(0.985));

/**
 * Cores das séries dos gráficos de leitura. No fundo claro, a série principal
 * usa um tom escuro da escala; no fundo escuro, um tom claro. A série
 * secundária fica no meio da escala, com luminosidade bem diferente da
 * principal, para que as duas se distingam também em tons de cinza.
 */
export const CORES_DAS_SERIES = {
  principalNoFundoClaro: converterParaHexadecimal(interpolateInferno(0.3)),
  secundariaNoFundoClaro: converterParaHexadecimal(interpolateInferno(0.68)),
  principalNoFundoEscuro: converterParaHexadecimal(interpolateInferno(0.88)),
  secundariaNoFundoEscuro: converterParaHexadecimal(interpolateInferno(0.55)),
};

export function montarCoresDasFaixas(quantidadeDeFaixas: number): string[] {
  return Array.from({ length: quantidadeDeFaixas }, (_, posicao) => {
    const fracao = posicao / (quantidadeDeFaixas - 1);
    const posicaoNaEscala = TRECHO_DO_MAPA.inicio + fracao * (TRECHO_DO_MAPA.fim - TRECHO_DO_MAPA.inicio);
    return converterParaHexadecimal(interpolateInferno(posicaoNaEscala));
  });
}

/** As escalas devolvem ora "rgb(r, g, b)", ora "#rrggbb"; o CSS gerado usa sempre a segunda forma. */
function converterParaHexadecimal(cor: string): string {
  if (cor.startsWith("#")) return cor;
  const componentes = cor.match(/\d+/g) ?? [];
  return `#${componentes.map((componente) => Number(componente).toString(16).padStart(2, "0")).join("")}`;
}
