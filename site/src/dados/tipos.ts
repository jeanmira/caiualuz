/** Formato dos arquivos JSON gravados pelo pipeline em ``data/processed``. */
import type { MesSemInterrupcoes } from "./meses_sem_dados.ts";

export interface Metadados {
  gerado_em: string;
  primeiro_ano: number;
  sigla_da_unidade_federativa: string;
  quantidade_de_municipios: number;
  distribuidoras: { sigla: string; nome: string; cnpj: string }[];
  escolha_de_conjuntos: { parcela_minima_das_interrupcoes: number };
  escolha_de_estacoes: {
    /** Estados cujas estações entram: o Paraná e os vizinhos. */
    unidades_federativas: string[];
    quantidade_maxima_por_municipio: number;
    distancia_maxima_em_quilometros: number;
  };
  limiares_de_clima: {
    rajada_em_quilometros_por_hora: number;
    chuva_em_milimetros_por_dia: number;
    minimo_de_horas_medidas_por_dia: number;
    /** Fração mínima dos dias de um ano com medição (0 a 1). */
    cobertura_minima_por_ano: number;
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
  sigla_da_distribuidora: string;
  /** Parcela das interrupções do município registradas neste conjunto (0 a 1). */
  parcela_das_interrupcoes: number;
  municipios_atendidos: string[];
  indicadores_por_ano: IndicadoresDeUmAno[];
  compensacoes_por_ano: CompensacoesDeUmAno[];
}

/** Conjunto extinto: mesma série, sem parcela (o arquivo de 2026 já não o traz) e com o fim. */
export interface ConjuntoAntecessorDoMunicipio
  extends Omit<ConjuntoDoMunicipio, "parcela_das_interrupcoes"> {
  /** Último dia com DEC publicado, no formato AAAA-MM-DD. */
  ultimo_dia_com_dados: string;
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
  tipo_de_dia: TipoDeDia;
  dias: number;
  interrupcoes: number;
  /** Ausente quando o período não tem nenhum dia desse tipo. */
  interrupcoes_por_dia: number | null;
  unidades_consumidoras_atingidas: number;
  unidades_consumidoras_atingidas_por_dia: number | null;
  mediana_de_restabelecimento_em_minutos: number | null;
}

/** O mesmo resumo, separado por ano. */
export interface ResumoDeUmTipoDeDiaNoAno extends ResumoDeUmTipoDeDia {
  ano: number;
}

/** Quanto do ano as estações mediram; abaixo do mínimo, o ano sai das métricas do tempo. */
export interface CoberturaDeUmAno {
  ano: number;
  dias_considerados: number;
  dias_com_medicao: number;
  cobertura: number;
  entra_na_comparacao: boolean;
}

export interface DiaEmDestaque {
  data: string;
  tipo_de_dia: TipoDeDia;
  interrupcoes: number;
  chuva_em_milimetros: number | null;
  rajada_maxima_em_quilometros_por_hora: number | null;
  /** Estação que forneceu o clima do dia; ausente quando nenhuma mediu. */
  codigo_da_estacao: string | null;
}

/** Resultado da separação entre clima severo e tempo bom com um par de limiares. */
export interface LinhaDeSensibilidade {
  chuva_em_milimetros_por_dia: number;
  rajada_em_quilometros_por_hora: number;
  limiares_em_uso: boolean;
  dias_de_clima_severo: number;
  dias_de_tempo_bom: number;
  dias_sem_dado: number;
  interrupcoes_em_clima_severo: number;
  interrupcoes_em_tempo_bom: number;
  interrupcoes_por_dia_em_clima_severo: number | null;
  interrupcoes_por_dia_em_tempo_bom: number | null;
  razao_entre_clima_severo_e_tempo_bom: number | null;
  /** Cada conjunto comparado com ele mesmo. */
  razao_ajustada: number | null;
  percentual_em_tempo_bom: number | null;
}

export interface EstacaoDoMunicipio {
  codigo_inmet: string;
  nome: string;
  /** Estado da estação: num município de fronteira pode ser SC, SP ou MS. */
  sigla_da_unidade_federativa: string;
  distancia_em_quilometros: number;
  /** Dias do período em que o clima do município veio desta estação. */
  dias_usados: number;
}

export interface IndicadoresDoMapaEmUmAno {
  ano: number;
  interrupcoes_por_mil_unidades_consumidoras: number | null;
  mediana_de_restabelecimento_em_minutos: number | null;
  percentual_em_tempo_bom: number | null;
}

export interface DadosDoMunicipio {
  municipio: {
    nome: string;
    sigla_da_unidade_federativa: string;
    endereco_da_pagina: string;
    codigo_ibge: string;
    populacao: number | null;
  };
  /** Em ordem de preferência: a primeira com medição no dia fornece o clima. */
  estacoes_meteorologicas: EstacaoDoMunicipio[];
  indicadores_do_mapa: IndicadoresDoMapaEmUmAno[];
  conjuntos: ConjuntoDoMunicipio[];
  /** Conjuntos extintos que contam os anos anteriores à criação dos atuais. */
  conjuntos_antecessores: ConjuntoAntecessorDoMunicipio[];
  interrupcoes: {
    por_ano: InterrupcoesDeUmAno[];
    por_faixa_de_duracao: { ano: number; faixa: string; quantidade: number }[];
    por_causa: { ano: number; causa: string; quantidade: number }[];
  };
  clima: {
    periodo: { inicio: string; fim: string };
    cobertura_por_ano: CoberturaDeUmAno[];
    resumo: ResumoDeUmTipoDeDia[];
    resumo_por_ano: ResumoDeUmTipoDeDiaNoAno[];
    dias_com_mais_interrupcoes: DiaEmDestaque[];
    /** Dias que ficariam sem dado se só a estação mais próxima fosse usada. */
    dias_sem_dado_so_com_a_estacao_mais_proxima: number;
    sensibilidade: LinhaDeSensibilidade[];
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
  sigla_da_distribuidora: string;
}

export interface Ranking {
  ano_de_referencia: number;
  conjuntos: ConjuntoDoRanking[];
}

export interface AutoDeInfracao {
  sigla_da_distribuidora: string;
  numero_do_auto: string;
  data_da_lavratura: string | null;
  natureza_da_fiscalizacao: string;
  tipo_de_penalidade: string;
  enquadramento: string;
  valor_em_reais: number | null;
  valor_apos_recursos_em_reais: number | null;
}

export interface DadosDasDistribuidoras {
  distribuidoras: { sigla: string; nome: string; quantidade_de_conjuntos: number }[];
  conjuntos_acima_do_limite_por_ano: {
    ano: number;
    conjuntos_com_limite: number;
    acima_do_limite_de_dec: number;
    acima_do_limite_de_fec: number;
    ano_completo: boolean;
  }[];
  compensacoes_por_ano: CompensacoesDeUmAno[];
  autos_de_infracao: AutoDeInfracao[];
  /** Interrupções de 3 minutos ou mais nos conjuntos que atendem o estado, cada conjunto uma vez. */
  interrupcoes_por_ano: { ano: number; quantidade: number; quantidade_nao_programada: number }[];
  /** Meses em que uma distribuidora não tem nenhuma interrupção no arquivo da ANEEL. */
  meses_sem_interrupcoes_no_arquivo: MesSemInterrupcoes[];
}

export interface ConjuntoDoMapa {
  codigo_do_conjunto: number;
  nome_do_conjunto: string;
  sigla_da_distribuidora: string;
  municipios_atendidos: string[];
  indicadores_por_ano: IndicadoresDeUmAno[];
}

export interface MunicipioDoMapa {
  codigo_ibge: string;
  nome: string;
  endereco_da_pagina: string;
  populacao: number | null;
  /** Nomes dos conjuntos elétricos principais do município. */
  conjuntos: string[];
  /** Siglas das distribuidoras desses conjuntos. */
  distribuidoras: string[];
  indicadores_por_ano: IndicadoresDoMapaEmUmAno[];
}

export interface Mapa {
  anos: number[];
  anos_incompletos: number[];
  ultimo_dia_com_interrupcoes: string;
  municipios: MunicipioDoMapa[];
  /** Municípios do estado sem interrupções registradas pelas distribuidoras analisadas. */
  municipios_sem_dados: { codigo_ibge: string; nome: string }[];
  conjuntos: ConjuntoDoMapa[];
  /** Interrupções do estado que não estão na página de nenhum município, por ano. */
  interrupcoes_fora_das_paginas_por_ano: {
    ano: number;
    interrupcoes: number;
    fora_das_paginas: number;
    percentual_fora_das_paginas: number;
  }[];
}

export interface EstacaoDoEstado {
  codigo_inmet: string;
  nome: string;
  sigla_da_unidade_federativa: string;
  latitude: number;
  longitude: number;
  dias_com_medicao: number;
}

export type UnidadeDaRazao = "registro" | "instante";
export type ComparacaoDaRazao = "agregada" | "conjunto" | "conjunto_e_mes";

/** Razão do estado com os limiares em uso, conforme o que se conta e com quem se compara. */
export interface RazaoPorMetodo {
  unidade: UnidadeDaRazao;
  comparacao: ComparacaoDaRazao;
  razao: number | null;
}

/** Resultado do estado com uma cobertura mínima por ano. */
export interface LinhaDaCobertura {
  cobertura_minima: number;
  pares_de_municipio_e_ano: number;
  pares_de_conjunto_e_ano: number;
  razao_entre_clima_severo_e_tempo_bom: number | null;
  razao_ajustada: number | null;
  percentual_em_tempo_bom: number | null;
}

export interface ClimaDoEstado {
  sensibilidade_da_cobertura: LinhaDaCobertura[];
  razao_por_metodo: RazaoPorMetodo[];
  periodo: { inicio: string; fim: string };
  /** Conjuntos elétricos somados na análise do estado. */
  quantidade_de_conjuntos: number;
  dias_sem_dado_so_com_a_estacao_mais_proxima: number;
  sensibilidade: LinhaDeSensibilidade[];
  estacoes: EstacaoDoEstado[];
  /** Distância da estação mais próxima ao município mais distante dela. */
  maior_distancia_da_estacao_mais_proxima_em_quilometros: number;
}
