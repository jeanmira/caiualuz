/** Busca de um município ou conjunto pelo nome digitado. */

export interface ItemComNome {
  chave: string;
  nome: string;
}

/** Tira acentos, maiúsculas e espaços sobrando, para comparar o que foi digitado. */
export function normalizarNome(nome: string): string {
  return nome
    .normalize("NFD")
    .replace(/\p{Diacritic}/gu, "")
    .toLowerCase()
    .trim()
    .replace(/\s+/g, " ");
}

/** Devolve o item com o nome digitado ou, se não houver, o primeiro que começa com ele. */
export function encontrarPorNome<Item extends ItemComNome>(
  textoDigitado: string,
  itens: Item[],
): Item | null {
  const procurado = normalizarNome(textoDigitado);
  if (procurado === "") return null;
  return (
    itens.find((item) => normalizarNome(item.nome) === procurado) ??
    itens.find((item) => normalizarNome(item.nome).startsWith(procurado)) ??
    null
  );
}
