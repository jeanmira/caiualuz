/**
 * Dados compactos da história de um município, servidos em
 * /municipio/<endereço>/historia.json e baixados quando a pessoa escolhe o
 * município na página inicial. Tudo já vem escrito como deve aparecer na tela.
 */
import { escreverAnoDasInterrupcoes, ehAnoDoFormatoNovo } from "../dados/anos_parciais.ts";
import { carregarRanking } from "../dados/carregar.ts";
import { calcularParcelaEmTempoBom } from "../dados/percentual_em_tempo_bom.ts";
import type { DadosDoMunicipio } from "../dados/tipos.ts";
import { formatarData, formatarInteiro, formatarNumero, formatarPercentual } from "../formatacao.ts";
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
  const resumo = new Map(municipio.clima.resumo.map((linha) => [linha.tipo_de_dia, linha]));
  const severo = resumo.get("clima_severo");
  const tempoBom = resumo.get("tempo_bom");
  const semDado = resumo.get("sem_dado_meteorologico");
  return {
    chave: municipio.municipio.codigo_ibge,
    nome: municipio.municipio.nome,
    endereco: enderecoDaPagina,
    anoDeReferencia,
    conjuntos: municipio.conjuntos.flatMap((conjunto) => {
      const doAno = conjunto.indicadores_por_ano.find((linha) => linha.ano === anoDeReferencia);
      if (!doAno?.dec || !doAno.limite_de_dec || !doAno.limite_de_fec) return [];
      return [
        {
          nome: conjunto.nome_do_conjunto,
          parcela: formatarPercentual(conjunto.parcela_das_interrupcoes),
          dec: `${formatarNumero(doAno.dec)} h`,
          limiteDeDec: `${formatarNumero(doAno.limite_de_dec)} h`,
          fracaoDoLimiteDeDec: Math.min(FRACAO_MAXIMA_DO_LIMITE, doAno.dec / doAno.limite_de_dec) / FRACAO_MAXIMA_DO_LIMITE,
          fec: formatarNumero(doAno.fec),
          limiteDeFec: formatarNumero(doAno.limite_de_fec),
          fracaoDoLimiteDeFec:
            Math.min(FRACAO_MAXIMA_DO_LIMITE, (doAno.fec ?? 0) / doAno.limite_de_fec) / FRACAO_MAXIMA_DO_LIMITE,
        },
      ];
    }),
    anos: municipio.indicadores_do_mapa.map((linha) => ({
      ano: escreverAnoDasInterrupcoes(linha.ano),
      valor: formatarValorDoIndicador("inteiro", linha.interrupcoes_por_mil_unidades_consumidoras),
      formatoNovo: ehAnoDoFormatoNovo(linha.ano),
    })),
    clima: {
      periodo: `${formatarData(municipio.clima.periodo.inicio)} a ${formatarData(municipio.clima.periodo.fim)}`,
      severo: {
        dias: formatarInteiro(severo?.dias ?? 0),
        porDia: formatarNumero(severo?.interrupcoes_por_dia ?? null, 1),
        valor: severo?.interrupcoes_por_dia ?? 0,
      },
      tempoBom: {
        dias: formatarInteiro(tempoBom?.dias ?? 0),
        porDia: formatarNumero(tempoBom?.interrupcoes_por_dia ?? null, 1),
        valor: tempoBom?.interrupcoes_por_dia ?? 0,
      },
      percentualEmTempoBom: formatarParcelaOuSemDado(calcularParcelaEmTempoBom(municipio.clima.resumo)),
      diasSemDado: formatarInteiro(semDado?.dias ?? 0),
      estacoes: municipio.estacoes_meteorologicas
        .map((estacao) => `${estacao.nome} (${estacao.codigo_inmet}, a ${estacao.distancia_em_quilometros} km)`)
        .join("; "),
    },
  };
}

function formatarParcelaOuSemDado(parcela: number | null): string {
  return parcela === null ? "sem dado" : `${formatarNumero(parcela * 100, 0)}%`;
}
