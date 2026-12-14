/**
 * Leitura dos arquivos gerados pelo pipeline.
 *
 * A leitura acontece só durante a construção do site: o navegador recebe HTML
 * pronto e nunca baixa estes arquivos.
 */

import { existsSync, readdirSync, readFileSync } from "node:fs";
import path from "node:path";

import type { FeatureCollection, MultiPolygon } from "geojson";
import type { Topology } from "topojson-specification";

import type {
  ClimaDoEstado,
  DadosDasDistribuidoras,
  DadosDoMunicipio,
  Mapa,
  Metadados,
  Ranking,
} from "./tipos";

// O comando de construção é executado dentro da pasta ``site``.
export type MalhaDosConjuntos = FeatureCollection<MultiPolygon> & { data_base: string | null };

const PASTA_DOS_DADOS = path.resolve(process.cwd(), "..", "data", "processed");

function lerArquivo<Formato>(caminhoRelativo: string): Formato {
  const caminho = path.join(PASTA_DOS_DADOS, caminhoRelativo);
  try {
    return JSON.parse(readFileSync(caminho, "utf-8")) as Formato;
  } catch (erro) {
    throw new Error(
      `Não foi possível ler ${caminho}. Execute antes o pipeline: python -m caiualuz processar`,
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

export function carregarDadosDasDistribuidoras(): DadosDasDistribuidoras {
  return lerArquivo<DadosDasDistribuidoras>("distribuidoras.json");
}

export function carregarMapa(): Mapa {
  return lerArquivo<Mapa>("mapa.json");
}

export function carregarClimaDoEstado(): ClimaDoEstado {
  return lerArquivo<ClimaDoEstado>("clima_do_estado.json");
}

/** Malha dos municípios do estado, publicada pelo IBGE em TopoJSON. */
export function carregarMalhaDosMunicipios(): Topology {
  return lerArquivo<Topology>("malha_dos_municipios.topojson");
}

/**
 * Contorno dos conjuntos elétricos, extraído das bases geográficas das
 * distribuidoras por "python -m caiualuz conjuntos". Esse comando baixa mais
 * de 1 GB e não faz parte da atualização semanal; sem o arquivo, o site é
 * construído só com a camada de municípios.
 */
export function carregarMalhaDosConjuntos(): MalhaDosConjuntos {
  const caminho = path.join(PASTA_DOS_DADOS, "malha_dos_conjuntos.geojson");
  if (!existsSync(caminho)) return { type: "FeatureCollection", features: [], data_base: null };
  return lerArquivo<MalhaDosConjuntos>("malha_dos_conjuntos.geojson");
}

/** Devolve os dados de todos os municípios, em ordem alfabética do endereço. */
export function carregarMunicipios(): DadosDoMunicipio[] {
  return readdirSync(path.join(PASTA_DOS_DADOS, "municipios"))
    .filter((nomeDoArquivo) => nomeDoArquivo.endsWith(".json"))
    .sort()
    .map((nomeDoArquivo) => lerArquivo<DadosDoMunicipio>(path.join("municipios", nomeDoArquivo)));
}

/** Dados de um município pelo endereço da página, como "toledo". */
export function carregarMunicipio(enderecoDaPagina: string): DadosDoMunicipio {
  return lerArquivo<DadosDoMunicipio>(path.join("municipios", `${enderecoDaPagina}.json`));
}
