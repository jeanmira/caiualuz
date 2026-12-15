/**
 * Dados do mapa no navegador, baixados uma vez só e compartilhados pelo
 * explorador e pela história da página inicial (nomes, endereços e valores
 * de cada município). Assim o HTML não repete esses dados em cada forma.
 */
import type { DadosDoMapa } from "./tipos.ts";

let dadosPedidos: Promise<DadosDoMapa> | undefined;

export function obterDadosDoMapa(): Promise<DadosDoMapa> {
  // Uma falha não fica guardada: a próxima tentativa baixa de novo.
  dadosPedidos ??= baixar().catch((erro: unknown) => {
    dadosPedidos = undefined;
    throw erro;
  });
  return dadosPedidos;
}

async function baixar(): Promise<DadosDoMapa> {
  const endereco = document.querySelector<HTMLElement>("[data-mapa]")?.dataset.enderecoDosDados ?? "";
  const resposta = await fetch(endereco);
  if (!resposta.ok) throw new Error(`Falha ao baixar ${endereco}: ${resposta.status}`);
  return (await resposta.json()) as DadosDoMapa;
}
