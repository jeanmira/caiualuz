/**
 * Aviso dos meses que faltam nos arquivos de interrupções da ANEEL.
 *
 * O pipeline lista em distribuidoras.json os meses em que uma distribuidora não
 * tem nenhuma interrupção no arquivo (junho de 2025 da Copel, por exemplo). O
 * total do ano não inclui esse mês, e o site diz isso ao lado do número em vez
 * de esconder a lacuna ou completá-la com estimativa.
 */
import { juntarComE } from "../formatacao.ts";
export interface MesSemInterrupcoes {
  sigla_da_distribuidora: string;
  ano: number;
  mes: number;
  /** Quantas interrupções o arquivo traz no mês: zero, ou muito menos que o normal da distribuidora. */
  interrupcoes: number;
}

interface NomeDaDistribuidora {
  sigla: string;
  nome: string;
}

const NOMES_DOS_MESES = [
  "janeiro", "fevereiro", "março", "abril", "maio", "junho",
  "julho", "agosto", "setembro", "outubro", "novembro", "dezembro",
];

/** Nome sem o complemento entre parênteses: "Cocel (Companhia ...)" vira "Cocel". */
function encurtarNome(nome: string): string {
  return nome.replace(/\s*\(.*\)\s*$/, "");
}

/**
 * Monta a frase do aviso, ou null quando não falta nenhum mês. Com
 * `siglasConsideradas`, só entram as distribuidoras dessa lista (as que
 * atendem um município, por exemplo). Com `anoConsiderado`, só os meses desse
 * ano, para os gráficos que mostram um ano só.
 */
export function montarAvisoDosMesesSemDados(
  lacunas: readonly MesSemInterrupcoes[],
  distribuidoras: readonly NomeDaDistribuidora[],
  siglasConsideradas?: ReadonlySet<string>,
  anoConsiderado?: number,
): string | null {
  const consideradas = lacunas.filter(
    (lacuna) =>
      (!siglasConsideradas || siglasConsideradas.has(lacuna.sigla_da_distribuidora)) &&
      (anoConsiderado === undefined || lacuna.ano === anoConsiderado),
  );
  if (consideradas.length === 0) return null;
  const nomePorSigla = new Map(distribuidoras.map((distribuidora) => [distribuidora.sigla, encurtarNome(distribuidora.nome)]));
  const trechos = consideradas.map(
    (lacuna) =>
      `da ${nomePorSigla.get(lacuna.sigla_da_distribuidora) ?? lacuna.sigla_da_distribuidora} em ` +
      `${NOMES_DOS_MESES[lacuna.mes - 1]} de ${lacuna.ano}`,
  );
  const variosAnos = new Set(consideradas.map((lacuna) => lacuna.ano)).size > 1;
  const variosMeses = consideradas.length > 1;
  const consequencia = variosAnos
    ? "os totais desses anos não incluem esses meses"
    : `o total desse ano não inclui ${variosMeses ? "esses meses" : "esse mês"}`;
  const trazemAlgumas = consideradas.some((lacuna) => lacuna.interrupcoes > 0);
  const inicio = trazemAlgumas ? "não trazem, ou trazem só em parte, as interrupções" : "não trazem interrupções";
  return `Os arquivos da ANEEL ${inicio} ${juntarComE(trechos)}; ${consequencia}.`;
}

interface DadosComLacunas {
  meses_sem_interrupcoes_no_arquivo: readonly MesSemInterrupcoes[];
  distribuidoras: readonly NomeDaDistribuidora[];
}

/** Aviso de um município: só as distribuidoras dos conjuntos dele, em todos os anos ou num só. */
export function avisarMesesSemDadosDoMunicipio(
  dados: DadosComLacunas,
  conjuntos: readonly { sigla_da_distribuidora: string }[],
  ano?: number,
): string | null {
  const siglas = new Set(conjuntos.map((conjunto) => conjunto.sigla_da_distribuidora));
  return montarAvisoDosMesesSemDados(dados.meses_sem_interrupcoes_no_arquivo, dados.distribuidoras, siglas, ano);
}
