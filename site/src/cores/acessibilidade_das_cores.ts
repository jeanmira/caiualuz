/**
 * Contas de acessibilidade de cor usadas nos testes e no relatório de cores.
 *
 * - Contraste: fórmula da WCAG 2.2 (razão entre as luminâncias relativas).
 * - Daltonismo: matrizes de Machado, Oliveira e Fernandes (2009), com
 *   severidade máxima, aplicadas no sRGB linear.
 * - Distância perceptual: diferença no espaço OKLab (Ottosson, 2020), em
 *   centésimos, para que 1 unidade seja uma diferença mínima perceptível.
 */

export const TIPOS_DE_VISAO = [
  "normal",
  "protanopia",
  "deuteranopia",
  "tritanopia",
  "cinza",
] as const;

export type TipoDeVisao = (typeof TIPOS_DE_VISAO)[number];

type Matriz = readonly [readonly number[], readonly number[], readonly number[]];
type Componentes = [number, number, number];

const MATRIZ_DE_CADA_DALTONISMO: Record<"protanopia" | "deuteranopia" | "tritanopia", Matriz> = {
  protanopia: [
    [0.152286, 1.052583, -0.204868],
    [0.114503, 0.786281, 0.099216],
    [-0.003882, -0.048116, 1.051998],
  ],
  deuteranopia: [
    [0.367322, 0.860646, -0.227968],
    [0.280085, 0.672501, 0.047413],
    [-0.01182, 0.04294, 0.968881],
  ],
  tritanopia: [
    [1.255528, -0.076749, -0.178779],
    [-0.078411, 0.930809, 0.147602],
    [0.004733, 0.691367, 0.3039],
  ],
};

// Pesos da luminância relativa da WCAG, que também servem para o tom de cinza.
const PESOS_DA_LUMINANCIA: Componentes = [0.2126, 0.7152, 0.0722];

export interface AvaliacaoDeUmaVisao {
  /** Se a luminosidade das faixas continua sempre crescendo (ou sempre caindo). */
  ordemMantida: boolean;
  /** Menor distância perceptual entre duas faixas vizinhas. */
  menorDistanciaEntreVizinhas: number;
  /** Contraste entre a faixa mais próxima do fundo e o próprio fundo. */
  contrasteDaFaixaMaisProximaDoFundo: number;
}

export function calcularContraste(primeiraCor: string, segundaCor: string): number {
  const [maisClara, maisEscura] = [calcularLuminancia(primeiraCor), calcularLuminancia(segundaCor)].sort(
    (primeira, segunda) => segunda - primeira,
  );
  return (maisClara + 0.05) / (maisEscura + 0.05);
}

export function simularVisaoDeCores(corHexadecimal: string, tipo: TipoDeVisao): string {
  const linear = lerComponentesLineares(corHexadecimal);
  if (tipo === "normal") return corHexadecimal;
  if (tipo === "cinza") {
    const luminancia = somarComPesos(linear, PESOS_DA_LUMINANCIA);
    return escreverHexadecimal([luminancia, luminancia, luminancia]);
  }
  const matriz = MATRIZ_DE_CADA_DALTONISMO[tipo];
  return escreverHexadecimal([
    somarComPesos(linear, matriz[0]),
    somarComPesos(linear, matriz[1]),
    somarComPesos(linear, matriz[2]),
  ]);
}

export function calcularDistanciaPerceptual(primeiraCor: string, segundaCor: string): number {
  const primeira = converterParaOklab(primeiraCor);
  const segunda = converterParaOklab(segundaCor);
  return Math.hypot(...primeira.map((componente, posicao) => componente - segunda[posicao])) * 100;
}

/** Avalia uma escala sequencial em cada tipo de visão, contra a cor do fundo em que ela aparece. */
export function avaliarEscalaSequencial(
  cores: string[],
  corDoFundo: string,
): Record<TipoDeVisao, AvaliacaoDeUmaVisao> {
  return Object.fromEntries(
    TIPOS_DE_VISAO.map((tipo) => [tipo, avaliarUmaVisao(cores, corDoFundo, tipo)]),
  ) as Record<TipoDeVisao, AvaliacaoDeUmaVisao>;
}

function avaliarUmaVisao(cores: string[], corDoFundo: string, tipo: TipoDeVisao): AvaliacaoDeUmaVisao {
  const simuladas = cores.map((cor) => simularVisaoDeCores(cor, tipo));
  const fundoSimulado = simularVisaoDeCores(corDoFundo, tipo);
  const luminosidades = simuladas.map((cor) => converterParaOklab(cor)[0]);
  const diferencas = luminosidades.slice(1).map((valor, posicao) => valor - luminosidades[posicao]);
  const distancias = simuladas
    .slice(1)
    .map((cor, posicao) => calcularDistanciaPerceptual(cor, simuladas[posicao]));
  const faixaMaisProximaDoFundo = simuladas.reduce((maisProxima, cor) =>
    calcularContraste(cor, fundoSimulado) < calcularContraste(maisProxima, fundoSimulado) ? cor : maisProxima,
  );
  return {
    ordemMantida: diferencas.every((diferenca) => diferenca > 0) || diferencas.every((diferenca) => diferenca < 0),
    menorDistanciaEntreVizinhas: Math.min(...distancias),
    contrasteDaFaixaMaisProximaDoFundo: calcularContraste(faixaMaisProximaDoFundo, fundoSimulado),
  };
}

function calcularLuminancia(corHexadecimal: string): number {
  return somarComPesos(lerComponentesLineares(corHexadecimal), PESOS_DA_LUMINANCIA);
}

function converterParaOklab(corHexadecimal: string): Componentes {
  const [vermelho, verde, azul] = lerComponentesLineares(corHexadecimal);
  const longo = Math.cbrt(0.4122214708 * vermelho + 0.5363325363 * verde + 0.0514459929 * azul);
  const medio = Math.cbrt(0.2119034982 * vermelho + 0.6806995451 * verde + 0.1073969566 * azul);
  const curto = Math.cbrt(0.0883024619 * vermelho + 0.2817188376 * verde + 0.6299787005 * azul);
  return [
    0.2104542553 * longo + 0.793617785 * medio - 0.0040720468 * curto,
    1.9779984951 * longo - 2.428592205 * medio + 0.4505937099 * curto,
    0.0259040371 * longo + 0.7827717662 * medio - 0.808675766 * curto,
  ];
}

/** Lê "#rrggbb" e devolve os três canais no sRGB linear, de 0 a 1. */
function lerComponentesLineares(corHexadecimal: string): Componentes {
  return [1, 3, 5].map((inicio) => {
    const componente = Number.parseInt(corHexadecimal.slice(inicio, inicio + 2), 16) / 255;
    return componente <= 0.04045 ? componente / 12.92 : ((componente + 0.055) / 1.055) ** 2.4;
  }) as Componentes;
}

function escreverHexadecimal(componentesLineares: Componentes): string {
  const canais = componentesLineares.map((linear) => {
    const limitado = Math.min(1, Math.max(0, linear));
    const comGama = limitado <= 0.0031308 ? limitado * 12.92 : 1.055 * limitado ** (1 / 2.4) - 0.055;
    return Math.round(comGama * 255)
      .toString(16)
      .padStart(2, "0");
  });
  return `#${canais.join("")}`;
}

function somarComPesos(componentes: Componentes, pesos: readonly number[]): number {
  return componentes.reduce((soma, componente, posicao) => soma + componente * pesos[posicao], 0);
}
