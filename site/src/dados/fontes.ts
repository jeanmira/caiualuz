/** Fontes oficiais citadas abaixo de cada gráfico e na página de metodologia. */

import type { Metadados } from "./tipos";

export interface Fonte {
  nome: string;
  endereco: string;
  /** Chave da data de atualização em ``metadados.json``; ausente quando a fonte não muda. */
  chaveDaAtualizacao?: keyof Metadados["fontes"];
}

const PORTAL_DA_ANEEL = "https://dadosabertos.aneel.gov.br/dataset";

export const FONTES = {
  indicadores: {
    nome: "ANEEL, Indicadores coletivos de continuidade (DEC e FEC)",
    endereco: `${PORTAL_DA_ANEEL}/indicadores-coletivos-de-continuidade-dec-e-fec`,
    chaveDaAtualizacao: "indicadores",
  },
  interrupcoes: {
    nome: "ANEEL, Interrupções de energia elétrica nas redes de distribuição",
    endereco: `${PORTAL_DA_ANEEL}/interrupcoes-de-energia-eletrica-nas-redes-de-distribuicao`,
    chaveDaAtualizacao: "interrupcoes",
  },
  municipiosDosConjuntos: {
    nome: "ANEEL, Indicadores de qualidade por município (ligação entre conjuntos e municípios)",
    endereco: `${PORTAL_DA_ANEEL}/indqual-municipio`,
    chaveDaAtualizacao: "municipios_dos_conjuntos",
  },
  autosDeInfracao: {
    nome: "ANEEL, Autos de infração",
    endereco: `${PORTAL_DA_ANEEL}/auto-de-infracao`,
    chaveDaAtualizacao: "autos_de_infracao",
  },
  clima: {
    nome: "INMET, Dados históricos das estações automáticas",
    endereco: "https://portal.inmet.gov.br/dadoshistoricos",
    chaveDaAtualizacao: "clima",
  },
  malha: {
    nome: "IBGE, Malha municipal (API de malhas)",
    endereco: "https://servicodados.ibge.gov.br/api/docs/malhas?versao=4",
  },
  baseGeografica: {
    nome: "ANEEL, Base de Dados Geográfica da Distribuidora (BDGD)",
    endereco: "https://dadosabertos-aneel.opendata.arcgis.com/",
  },
  populacao: {
    nome: "IBGE, Censo Demográfico 2022 (tabela 4709)",
    endereco: "https://sidra.ibge.gov.br/tabela/4709",
  },
} satisfies Record<string, Fonte>;
