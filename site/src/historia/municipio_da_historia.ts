/**
 * Dados compactos da história de um município, servidos em
 * /municipio/<endereço>/historia.json e baixados quando a pessoa escolhe o
 * município na página inicial. Tudo já vem escrito como deve aparecer na tela.
 */
import { escreverAnoDasInterrupcoes, ehAnoDoFormatoNovo, PRIMEIRO_ANO_DO_FORMATO_NOVO } from "../dados/anos_parciais.ts";
import { carregarRanking } from "../dados/carregar.ts";
import { calcularParcelaEmTempoBom } from "../dados/percentual_em_tempo_bom.ts";
import type { DadosDoMunicipio } from "../dados/tipos.ts";
import {
  formatarData,
  formatarInteiro,
  formatarInterrupcoesPorDia,
  formatarNumero,
  formatarPercentual,
} from "../formatacao.ts";
import { formatarValorDoIndicador } from "../mapa/indicadores.ts";

export interface ConjuntoDaHistoria {
  nome: string;
  parcela: string;
  dec: string;
  limiteDeDec: string;
  fracaoDoLimiteDeDec: number;
  fec: string;
  limiteDeFec: string;
  fracaoDoLimiteDeFec: number;
}

export interface HistoriaDoMunicipio {
  chave: string;
  nome: string;
  endereco: string;
  anoDeReferencia: number;
  conjuntos: ConjuntoDaHistoria[];
  anos: { ano: string; valor: string; formatoNovo: boolean }[];
  clima: {
    periodo: string;
    severo: { dias: string; porDia: string; valor: number };
    tempoBom: { dias: string; porDia: string; valor: number };
    percentualEmTempoBom: string;
    diasSemDado: string;
    estacoes: string;
  };
}

// Medida que limita a barra: um conjunto com o dobro do limite enche o trilho.
const FRACAO_MAXIMA_DO_LIMITE = 2;

export function montarHistoriaDoMunicipio(municipio: DadosDoMunicipio, enderecoDaPagina: string): HistoriaDoMunicipio {
  const anoDeReferencia = carregarRanking().ano_de_referencia;
  return {
    chave: municipio.municipio.codigo_ibge,
    nome: municipio.municipio.nome,
    endereco: enderecoDaPagina,
    anoDeReferencia,
    conjuntos: municipio.conjuntos.flatMap((conjunto) => montarConjuntoDaHistoria(conjunto, anoDeReferencia)),
    anos: municipio.indicadores_do_mapa.map((linha) => ({
      ano: escreverAnoDasInterrupcoes(linha.ano),
      valor: formatarValorDoIndicador("inteiro", linha.interrupcoes_por_mil_unidades_consumidoras),
      formatoNovo: ehAnoDoFormatoNovo(linha.ano),
    })),
    clima: montarClimaDaHistoria(municipio),
  };
}

type ConjuntoDoMunicipio = DadosDoMunicipio["conjuntos"][number];

/** DEC e FEC do ano de referência comparados aos limites; sem indicadores do ano, o conjunto fica de fora. */
function montarConjuntoDaHistoria(conjunto: ConjuntoDoMunicipio, anoDeReferencia: number): ConjuntoDaHistoria[] {
  const doAno = conjunto.indicadores_por_ano.find((linha) => linha.ano === anoDeReferencia);
  if (!doAno?.dec || !doAno.limite_de_dec || !doAno.limite_de_fec) return [];
  return [
    {
      nome: conjunto.nome_do_conjunto,
      // Só o formato novo do arquivo informa o município de cada interrupção.
      parcela:
        `${formatarPercentual(conjunto.parcela_das_interrupcoes)} das interrupções registradas no ` +
        `município desde ${PRIMEIRO_ANO_DO_FORMATO_NOVO}`,
      dec: `${formatarNumero(doAno.dec)} h`,
      limiteDeDec: `${formatarNumero(doAno.limite_de_dec)} h`,
      fracaoDoLimiteDeDec: calcularFracaoDoLimite(doAno.dec, doAno.limite_de_dec),
      fec: formatarNumero(doAno.fec),
      limiteDeFec: formatarNumero(doAno.limite_de_fec),
      fracaoDoLimiteDeFec: calcularFracaoDoLimite(doAno.fec ?? 0, doAno.limite_de_fec),
    },
  ];
}

/** Fração do trilho ocupada pela barra: o dobro do limite enche o trilho. */
function calcularFracaoDoLimite(valor: number, limite: number): number {
  return Math.min(FRACAO_MAXIMA_DO_LIMITE, valor / limite) / FRACAO_MAXIMA_DO_LIMITE;
}

type ResumoDoTipoDeDia = DadosDoMunicipio["clima"]["resumo"][number];

function montarTipoDeDia(linha: ResumoDoTipoDeDia | undefined): HistoriaDoMunicipio["clima"]["severo"] {
  return {
    dias: formatarInteiro(linha?.dias ?? 0),
    porDia: formatarInterrupcoesPorDia(linha?.interrupcoes_por_dia ?? null),
    valor: linha?.interrupcoes_por_dia ?? 0,
  };
}

function montarClimaDaHistoria(municipio: DadosDoMunicipio): HistoriaDoMunicipio["clima"] {
  const resumo = new Map(municipio.clima.resumo.map((linha) => [linha.tipo_de_dia, linha]));
  return {
    periodo: `${formatarData(municipio.clima.periodo.inicio)} a ${formatarData(municipio.clima.periodo.fim)}`,
    severo: montarTipoDeDia(resumo.get("clima_severo")),
    tempoBom: montarTipoDeDia(resumo.get("tempo_bom")),
    percentualEmTempoBom: formatarParcelaOuSemDado(calcularParcelaEmTempoBom(municipio.clima.resumo)),
    diasSemDado: formatarInteiro(resumo.get("sem_dado_meteorologico")?.dias ?? 0),
    estacoes: municipio.estacoes_meteorologicas
      .map(
        (estacao) =>
          `${estacao.nome}/${estacao.sigla_da_unidade_federativa} (${estacao.codigo_inmet}, a ${estacao.distancia_em_quilometros} km)`,
      )
      .join("; "),
  };
}

function formatarParcelaOuSemDado(parcela: number | null): string {
  return parcela === null ? "sem dado" : formatarPercentual(parcela);
}
