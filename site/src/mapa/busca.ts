/** Busca de um município ou conjunto pelo nome digitado. */

export interface ItemComNome {
  chave: string;
  nome: string;
}

const MAXIMO_DE_NOMES_NO_AVISO = 6;

/** Tira acentos, maiúsculas e espaços sobrando, e escreve "d'Oeste" como "do oeste". */
export function normalizarNome(nome: string): string {
  return nome
    .normalize("NFD")
    .replace(/\p{Diacritic}/gu, "")
    .toLowerCase()
    .replace(/\bd['’´`]\s*/g, "do ")
    .trim()
    .replace(/\s+/g, " ");
}

/** O item com o nome digitado ou, se não houver, todos os que começam com ele. */
export function listarPorNome<Item extends ItemComNome>(textoDigitado: string, itens: Item[]): Item[] {
  const procurado = normalizarNome(textoDigitado);
  if (procurado === "") return [];
  const exatos = itens.filter((item) => normalizarNome(item.nome) === procurado);
  return exatos.length > 0 ? exatos : itens.filter((item) => normalizarNome(item.nome).startsWith(procurado));
}

/** Diz por que a busca não escolheu nada: nenhum nome, ou vários com o mesmo começo. */
export function descreverBuscaSemEscolha(encontrados: ItemComNome[]): string {
  if (encontrados.length === 0) return "Nenhum nome encontrado.";
  const nomes = encontrados.slice(0, MAXIMO_DE_NOMES_NO_AVISO).map((item) => item.nome).join(", ");
  const restantes = encontrados.length - MAXIMO_DE_NOMES_NO_AVISO;
  return `Há ${encontrados.length} nomes com esse começo: ${nomes}${restantes > 0 ? ` e mais ${restantes}` : ""}. Escreva o nome completo.`;
}
