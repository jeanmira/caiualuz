/** Leitura da análise de sensibilidade: o que se mantém em todas as combinações de limiares. */
import type { LinhaDeSensibilidade } from "./tipos.ts";

export interface ResumoDaSensibilidade {
  quantidadeDeCombinacoes: number;
  /** Razões ajustadas: cada conjunto comparado com ele mesmo. */
  menorRazao: number;
  maiorRazao: number;
  menorPercentualEmTempoBom: number;
  maiorPercentualEmTempoBom: number;
  /** Em todas as combinações, o dia de clima severo teve mais interrupções que o de tempo bom. */
  climaSeveroSempreTemMaisInterrupcoesPorDia: boolean;
  /** Em todas as combinações, mais da metade das interrupções começou em tempo bom. */
  maioriaSempreComecaEmTempoBom: boolean;
}

const METADE_EM_PERCENTUAL = 50;

type LinhaComResultado = Pick<LinhaDeSensibilidade, "razao_ajustada" | "percentual_em_tempo_bom">;

export function resumirSensibilidade(linhas: LinhaComResultado[]): ResumoDaSensibilidade {
  const razoes = linhas.flatMap((linha) => linha.razao_ajustada ?? []);
  const percentuais = linhas.flatMap((linha) => linha.percentual_em_tempo_bom ?? []);
  return {
    quantidadeDeCombinacoes: linhas.length,
    menorRazao: Math.min(...razoes),
    maiorRazao: Math.max(...razoes),
    menorPercentualEmTempoBom: Math.min(...percentuais),
    maiorPercentualEmTempoBom: Math.max(...percentuais),
    climaSeveroSempreTemMaisInterrupcoesPorDia:
      razoes.length === linhas.length && razoes.every((razao) => razao > 1),
    maioriaSempreComecaEmTempoBom:
      percentuais.length === linhas.length &&
      percentuais.every((percentual) => percentual > METADE_EM_PERCENTUAL),
  };
}

export function buscarLinhaEmUso(linhas: LinhaDeSensibilidade[]): LinhaDeSensibilidade {
  const linhaEmUso = linhas.find((linha) => linha.limiares_em_uso);
  if (!linhaEmUso) throw new Error("A análise de sensibilidade não traz os limiares em uso.");
  return linhaEmUso;
}
