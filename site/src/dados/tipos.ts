/** Formato dos arquivos JSON gravados pelo pipeline em ``data/processed``. */

export interface Metadados {
  gerado_em: string;
  primeiro_ano: number;
  limiares_de_clima: {
    rajada_em_quilometros_por_hora: number;
    chuva_em_milimetros_por_dia: number;
    minimo_de_horas_medidas_por_dia: number;
  };
  fontes: Record<
    "indicadores" | "interrupcoes" | "clima" | "municipios_dos_conjuntos" | "autos_de_infracao",
    { atualizado_em: string | null }
  >;
}

export interface IndicadoresDeUmAno {
  ano: number;
  dec: number | null;
  limite_de_dec: number | null;
  razao_de_dec: number | null;
  fec: number | null;
  limite_de_fec: number | null;
  razao_de_fec: number | null;
  meses_com_dado: number;
  ano_completo: boolean;
  consumidores: number | null;
}

export interface CompensacoesDeUmAno {
  ano: number;
  valor_pago_em_reais: number;
  quantidade_de_compensacoes: number;
  meses_com_dado: number;
}

export interface ConjuntoDoMunicipio {
  codigo_do_conjunto: number;
  nome_do_conjunto: string;
  municipios_atendidos: string[];
  indicadores_por_ano: IndicadoresDeUmAno[];
  compensacoes_por_ano: CompensacoesDeUmAno[];
}

export interface InterrupcoesDeUmAno {
  ano: number;
  quantidade: number;
  quantidade_programada: number;
  quantidade_nao_programada: number;
  unidades_consumidoras_atingidas: number;
  mediana_de_restabelecimento_em_minutos: number | null;
}

export type TipoDeDia = "clima_severo" | "tempo_bom" | "sem_dado_meteorologico";

export interface ResumoDeUmTipoDeDia {
  ano?: number;
  tipo_de_dia: TipoDeDia;
  dias: number;
  interrupcoes: number;
  /** Ausente quando o período não tem nenhum dia desse tipo. */
  interrupcoes_por_dia: number | null;
  unidades_consumidoras_atingidas: number;
  unidades_consumidoras_atingidas_por_dia: number | null;
  mediana_de_restabelecimento_em_minutos: number | null;
}

export interface DiaEmDestaque {
  data: string;
  tipo_de_dia: TipoDeDia;
  interrupcoes: number;
  chuva_em_milimetros: number | null;
  rajada_maxima_em_quilometros_por_hora: number | null;
}

export interface DadosDoMunicipio {
  municipio: {
    nome: string;
    sigla_da_unidade_federativa: string;
    endereco_da_pagina: string;
    codigo_ibge: string;
    populacao: number | null;
  };
  estacao_meteorologica: { codigo_inmet: string; nome: string; distancia_em_quilometros: number };
  conjuntos: ConjuntoDoMunicipio[];
  interrupcoes: {
    por_ano: InterrupcoesDeUmAno[];
    por_mes: { ano: number; mes: number; quantidade: number }[];
    por_faixa_de_duracao: { ano: number; faixa: string; quantidade: number }[];
    por_causa: { ano: number; causa: string; quantidade: number }[];
  };
  clima: {
    periodo: { inicio: string; fim: string };
    resumo: ResumoDeUmTipoDeDia[];
    resumo_por_ano: ResumoDeUmTipoDeDia[];
    dias_com_mais_interrupcoes: DiaEmDestaque[];
  };
}

export interface ConjuntoDoRanking {
  posicao: number | null;
  codigo_do_conjunto: number;
  nome_do_conjunto: string;
  dec: number | null;
  limite_de_dec: number | null;
  razao_de_dec: number | null;
  fec: number | null;
  limite_de_fec: number | null;
  razao_de_fec: number | null;
  consumidores: number | null;
  municipios_atendidos: string[];
}

export interface Ranking {
  ano_de_referencia: number;
  conjuntos: ConjuntoDoRanking[];
}

export interface AutoDeInfracao {
  numero_do_auto: string;
  data_da_lavratura: string | null;
  natureza_da_fiscalizacao: string;
  tipo_de_penalidade: string;
  enquadramento: string;
  valor_em_reais: number | null;
  valor_apos_recursos_em_reais: number | null;
}

export interface DadosDaDistribuidora {
  sigla: string;
  conjuntos_acima_do_limite_por_ano: {
    ano: number;
    conjuntos_com_limite: number;
    acima_do_limite_de_dec: number;
    acima_do_limite_de_fec: number;
    ano_completo: boolean;
  }[];
  compensacoes_por_ano: CompensacoesDeUmAno[];
  autos_de_infracao: AutoDeInfracao[];
}
