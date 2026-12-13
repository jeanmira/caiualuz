/**
 * Registro público das correções feitas no conteúdo do site.
 *
 * Toda correção de número, de texto ou de atribuição entra aqui, com a data,
 * mesmo quando o erro foi encontrado pelo próprio projeto. Mudanças só de
 * aparência não entram.
 */

export interface Correcao {
  /** Data da correção, no formato AAAA-MM-DD. */
  data: string;
  pagina: string;
  oQueEstavaErrado: string;
  oQueFoiFeito: string;
}

export const REGISTRO_DE_CORRECOES: Correcao[] = [
  {
    data: "2026-12-13",
    pagina: "Início",
    oQueEstavaErrado:
      "O texto do gráfico de conjuntos com DEC acima do limite dizia que, em 2025, eram 167 " +
      "conjuntos. 167 é o total de conjuntos com o ano completo, e não o número dos que " +
      "passaram do limite.",
    oQueFoiFeito:
      "O texto passou a dizer quantos conjuntos ficaram acima do limite de DEC em 2025 entre " +
      "os 167 com o ano completo (35, nos dados da ANEEL de 05/12/2026). O erro existiu só " +
      "antes da publicação do site.",
  },
];
