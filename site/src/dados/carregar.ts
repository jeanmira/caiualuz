/**
 * Leitura dos arquivos gerados pelo pipeline.
 *
 * A leitura acontece só durante a construção do site: o navegador recebe HTML
 * pronto e nunca baixa estes arquivos.
 */

import { readdirSync, readFileSync } from "node:fs";
import path from "node:path";

import type { DadosDaDistribuidora, DadosDoMunicipio, Metadados, Ranking } from "./tipos";

// O comando de construção é executado dentro da pasta ``site``.
const PASTA_DOS_DADOS = path.resolve(process.cwd(), "..", "data", "processed");

function lerArquivo<Formato>(caminhoRelativo: string): Formato {
  const caminho = path.join(PASTA_DOS_DADOS, caminhoRelativo);
  try {
    return JSON.parse(readFileSync(caminho, "utf-8")) as Formato;
  } catch (erro) {
    throw new Error(
      `Não foi possível ler ${caminho}. Execute antes o pipeline: python -m cadealuz processar`,
      { cause: erro },
    );
  }
}

export function carregarMetadados(): Metadados {
  return lerArquivo<Metadados>("metadados.json");
}

export function carregarRanking(): Ranking {
  return lerArquivo<Ranking>("ranking_de_conjuntos.json");
}

export function carregarDadosDaDistribuidora(): DadosDaDistribuidora {
  return lerArquivo<DadosDaDistribuidora>("distribuidora.json");
}

/** Devolve os dados de todos os municípios, em ordem alfabética do endereço. */
export function carregarMunicipios(): DadosDoMunicipio[] {
  return readdirSync(path.join(PASTA_DOS_DADOS, "municipios"))
    .filter((nomeDoArquivo) => nomeDoArquivo.endsWith(".json"))
    .sort()
    .map((nomeDoArquivo) => lerArquivo<DadosDoMunicipio>(path.join("municipios", nomeDoArquivo)));
}
