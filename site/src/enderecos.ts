/** Montagem dos endereços internos, respeitando o caminho base do site. */

const CAMINHO_BASE = import.meta.env.BASE_URL.replace(/\/$/, "");

/** Devolve o endereço de uma página interna, por exemplo ``/ranking/``. */
export function montarEndereco(caminho: string): string {
  return `${CAMINHO_BASE}${caminho}`;
}

export function enderecoDoMunicipio(enderecoDaPagina: string): string {
  return montarEndereco(`/municipio/${enderecoDaPagina}/`);
}
