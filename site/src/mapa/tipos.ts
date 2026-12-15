/**
 * Formato dos dados compactos que o mapa usa, tanto na construção do site
 * (para pintar o SVG) quanto no navegador (para trocar de indicador e de ano).
 */
import type { ChaveDaCamada, TipoDeValor } from "./indicadores.ts";

export type ValorDoMapa = number | null;

export interface IndicadorDoMapa {
  titulo: string;
  complemento: string;
  tipo: TipoDeValor;
  /** Aviso próprio do indicador nos anos do formato novo do arquivo de interrupções; ausente quando não há. */
  notaDoFormatoNovo?: string;
  /** Por que um município pode aparecer "sem dado" neste indicador; ausente quando não há motivo próprio. */
  motivoDoSemDado?: string;
  /** Valores que separam as faixas de cor; valem para todos os anos. */
  limites: number[];
  /** Texto de cada faixa na legenda, da mais baixa para a mais alta. */
  rotulos: string[];
}

export interface ItemDoMapa {
  /** Código do município no IBGE ou do conjunto elétrico na ANEEL. */
  chave: string;
  nome: string;
  /** Endereço da página com os detalhes; ausente quando não há página. */
  endereco: string | null;
  /** Linha de contexto do painel: conjuntos e distribuidoras, ou municípios atendidos. */
  descricao: string;
  /** ``valores[indicador][ano]``, na ordem dos indicadores da camada e dos anos do mapa. */
  valores: ValorDoMapa[][];
}

export interface CamadaDoMapa {
  indicadores: IndicadorDoMapa[];
  itens: ItemDoMapa[];
}

export interface DadosDoMapa {
  anos: number[];
  anosIncompletos: number[];
  /** Posição, em ``anos``, do ano que o mapa mostra ao abrir. */
  posicaoDoAnoInicial: number;
  /** Texto que acompanha um ano incompleto, por exemplo "dados até 30/09/2026". */
  avisoDeAnoIncompleto: string;
  /** Aviso do ano parcial na camada de conjuntos, cujo DEC e FEC vêm de um arquivo sem mudança de formato. */
  avisoDoAnoParcialDosConjuntos: string;
  camadas: Record<ChaveDaCamada, CamadaDoMapa>;
}

export interface FormaDoConjunto {
  chave: string;
  desenho: string;
}
