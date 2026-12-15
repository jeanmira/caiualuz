/**
 * Textos da cobertura das estações: um ano só entra nas métricas que dependem
 * do tempo se as estações mediram a fração mínima dos dias dele.
 */
import { formatarPercentual, juntarComE } from "../formatacao.ts";
import type { CoberturaDeUmAno } from "./tipos.ts";

/** Motivo do "sem dado", para a dica, o painel e as tabelas. */
export function descreverMotivoDaFaltaDeCobertura(coberturaMinima: number): string {
  return `a estação do INMET mediu menos de ${formatarPercentual(coberturaMinima)} dos dias do ano`;
}

/** Frase com os anos que ficaram fora da comparação e a cobertura de cada um; nula quando não há. */
export function descreverAnosSemCobertura(coberturaPorAno: readonly CoberturaDeUmAno[], coberturaMinima: number): string | null {
  const fora = coberturaPorAno.filter((linha) => !linha.entra_na_comparacao);
  if (fora.length === 0) return null;
  const anos = juntarComE(fora.map((linha) => `${linha.ano} (${formatarPercentual(linha.cobertura)} dos dias medidos)`));
  const sujeito = fora.length === 1 ? `O ano de ${anos} fica` : `Os anos de ${anos} ficam`;
  return (
    `${sujeito} fora da comparação com o tempo: as estações usadas mediram menos de ` +
    `${formatarPercentual(coberturaMinima)} dos dias. As contagens de interrupções não mudam.`
  );
}
