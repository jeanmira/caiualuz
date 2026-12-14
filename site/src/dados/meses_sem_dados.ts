/**
 * Aviso dos meses que faltam nos arquivos de interrupções da ANEEL.
 *
 * O pipeline lista em distribuidoras.json os meses em que uma distribuidora não
 * tem nenhuma interrupção no arquivo (junho de 2025 da Copel, por exemplo). O
 * total do ano não inclui esse mês, e o site diz isso ao lado do número em vez
 * de esconder a lacuna ou completá-la com estimativa.
 */
export interface MesSemInterrupcoes {
  sigla_da_distribuidora: string;
  ano: number;
  mes: number;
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

function juntarComE(partes: string[]): string {
  return partes.length <= 1 ? partes.join("") : `${partes.slice(0, -1).join(", ")} e ${partes.at(-1)}`;
}

/**
 * Monta a frase do aviso, ou null quando não falta nenhum mês. Com
 * `siglasConsideradas`, só entram as distribuidoras dessa lista (as que
 * atendem um município, por exemplo).
 */
export function montarAvisoDosMesesSemDados(
  lacunas: readonly MesSemInterrupcoes[],
  distribuidoras: readonly NomeDaDistribuidora[],
  siglasConsideradas?: ReadonlySet<string>,
): string | null {
  const consideradas = lacunas.filter(
    (lacuna) => !siglasConsideradas || siglasConsideradas.has(lacuna.sigla_da_distribuidora),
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
  return `Os arquivos da ANEEL não trazem interrupções ${juntarComE(trechos)}; ${consequencia}.`;
}
