/** Indicadores que o mapa sabe colorir, em cada uma das duas divisões (camadas). */
import { AVISO_DE_FORA_DA_ANALISE_DE_CLIMA } from "../dados/anos_parciais.ts";
import { formatarDuracao, formatarInteiro, TEXTO_PARA_VALOR_AUSENTE } from "../formatacao.ts";

export type TipoDeValor = "inteiro" | "duracao" | "percentual";
export type ChaveDaCamada = "municipios" | "conjuntos";

export interface DefinicaoDoIndicador {
  /** Nome do campo nos arquivos do pipeline. */
  campo: string;
  /** Texto principal do botão. */
  titulo: string;
  /** Texto menor do botão, com a unidade. */
  complemento: string;
  tipo: TipoDeValor;
  /** Multiplicador aplicado ao valor do arquivo (as razões viram percentuais). */
  fator: number;
  /** Aviso próprio do indicador nos anos do formato novo do arquivo de interrupções. */
  notaDoFormatoNovo?: string;
  /** Múltiplo para o qual os limites das faixas são arredondados. */
  passoDasFaixas: number;
  /** Limites fixos; quando ausentes, são calculados pela distribuição dos valores. */
  limitesFixos?: number[];
}

// Na camada de conjuntos as faixas são fixas e giram em torno de 100%, que é
// o limite definido pela ANEEL para o conjunto naquele ano.
const LIMITES_EM_PERCENTUAL_DO_LIMITE_DA_ANEEL = [50, 75, 100, 125, 150];

export const INDICADORES_DE_CADA_CAMADA: Record<ChaveDaCamada, DefinicaoDoIndicador[]> = {
  municipios: [
    {
      campo: "interrupcoes_por_mil_unidades_consumidoras",
      titulo: "Interrupções",
      complemento: "por mil unidades consumidoras",
      tipo: "inteiro",
      fator: 1,
      passoDasFaixas: 5,
    },
    {
      campo: "mediana_de_restabelecimento_em_minutos",
      titulo: "Tempo para a luz voltar",
      complemento: "mediana das interrupções não programadas",
      tipo: "duracao",
      fator: 1,
      passoDasFaixas: 5,
    },
    {
      campo: "percentual_em_tempo_bom",
      titulo: "Quedas em tempo bom",
      complemento: "% das interrupções não programadas",
      notaDoFormatoNovo: AVISO_DE_FORA_DA_ANALISE_DE_CLIMA,
      tipo: "percentual",
      fator: 1,
      passoDasFaixas: 1,
    },
  ],
  conjuntos: [
    {
      campo: "razao_de_dec",
      titulo: "DEC (duração)",
      complemento: "% do limite da ANEEL no ano",
      tipo: "percentual",
      fator: 100,
      passoDasFaixas: 1,
      limitesFixos: LIMITES_EM_PERCENTUAL_DO_LIMITE_DA_ANEEL,
    },
    {
      campo: "razao_de_fec",
      titulo: "FEC (frequência)",
      complemento: "% do limite da ANEEL no ano",
      tipo: "percentual",
      fator: 100,
      passoDasFaixas: 1,
      limitesFixos: LIMITES_EM_PERCENTUAL_DO_LIMITE_DA_ANEEL,
    },
  ],
};

export const NOME_DE_CADA_CAMADA: Record<ChaveDaCamada, string> = {
  municipios: "Por município",
  conjuntos: "Por conjunto elétrico",
};

export function formatarValorDoIndicador(tipo: TipoDeValor, valor: number | null): string {
  if (valor === null) return TEXTO_PARA_VALOR_AUSENTE;
  if (tipo === "duracao") return formatarDuracao(valor);
  if (tipo === "percentual") return `${formatarInteiro(valor)}%`;
  return formatarInteiro(valor);
}

/** Textos da legenda: "até 80", "80 a 100", ..., "210 ou mais". */
export function montarRotulosDasFaixas(limites: number[], tipo: TipoDeValor): string[] {
  const textos = limites.map((limite) => formatarValorDoIndicador(tipo, limite));
  return [
    `menos de ${textos[0]}`,
    ...textos.slice(1).map((texto, posicao) => `${textos[posicao]} a ${texto}`),
    `${textos.at(-1)} ou mais`,
  ];
}
