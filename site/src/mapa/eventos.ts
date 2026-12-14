/**
 * Eventos da página inicial. Clicar num município do mapa da história pede a
 * escolha dele; quem cuida da escolha (busca, endereço da página e história do
 * município) é o módulo de escolha.
 */
export const EVENTO_DE_ESCOLHER_MUNICIPIO = "caiualuz:escolher-municipio";

export interface PedidoDeEscolha {
  endereco: string;
}

export function pedirEscolhaDeMunicipio(endereco: string): void {
  document.dispatchEvent(
    new CustomEvent<PedidoDeEscolha>(EVENTO_DE_ESCOLHER_MUNICIPIO, { detail: { endereco } }),
  );
}
