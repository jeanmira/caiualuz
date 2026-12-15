/**
 * Junta, durante a construção do site, tudo de que o mapa precisa: os dados
 * compactos e as formas já projetadas. A página inicial e os dois arquivos
 * JSON servidos ao navegador partem do mesmo resultado.
 */
import {
  carregarMalhaDosConjuntos,
  carregarMalhaDosMunicipios,
  carregarMapa,
  carregarMetadados,
  carregarRanking,
} from "../dados/carregar.ts";
import { enderecoDoMunicipio, montarEndereco } from "../enderecos.ts";
import { montarDadosDoMapa } from "./dados_do_mapa.ts";
import {
  desenharMalhaDosConjuntos,
  desenharMalhaDosMunicipios,
  type FormaDesenhada,
  type MalhaDesenhada,
} from "./malha.ts";
import type { DadosDoMapa } from "./tipos.ts";

// Nome da propriedade com o código do município na malha do IBGE.
const PROPRIEDADE_DO_CODIGO_DO_MUNICIPIO = "codarea";
const PROPRIEDADE_DO_CODIGO_DO_CONJUNTO = "codigo_do_conjunto";

export interface MapaMontado {
  dados: DadosDoMapa;
  malhaDosMunicipios: MalhaDesenhada;
  formasDosConjuntos: FormaDesenhada[];
  /** Data a que se refere o contorno dos conjuntos, no formato "2025-12-31". */
  dataBaseDosConjuntos: string | null;
}

let mapaMontado: MapaMontado | undefined;

/** Monta o mapa na primeira chamada e reaproveita o resultado nas seguintes. */
export function obterMapaMontado(): MapaMontado {
  mapaMontado ??= montarMapa();
  return mapaMontado;
}

function montarMapa(): MapaMontado {
  const conjuntosNoRanking = new Set(
    carregarRanking().conjuntos.map((conjunto) => conjunto.codigo_do_conjunto),
  );
  const dados = montarDadosDoMapa(carregarMapa(), {
    doMunicipio: enderecoDoMunicipio,
    doConjunto: (codigo) =>
      conjuntosNoRanking.has(codigo) ? montarEndereco(`/ranking/#conjunto-${codigo}`) : null,
  }, carregarMetadados().limiares_de_clima.cobertura_minima_por_ano);
  const malhaDosMunicipios = desenharMalhaDosMunicipios(
    carregarMalhaDosMunicipios(),
    PROPRIEDADE_DO_CODIGO_DO_MUNICIPIO,
  );
  const malhaDosConjuntos = carregarMalhaDosConjuntos();
  return {
    dados,
    malhaDosMunicipios,
    formasDosConjuntos: desenharMalhaDosConjuntos(
      malhaDosConjuntos,
      malhaDosMunicipios.projecao,
      PROPRIEDADE_DO_CODIGO_DO_CONJUNTO,
    ),
    dataBaseDosConjuntos: malhaDosConjuntos.data_base,
  };
}
