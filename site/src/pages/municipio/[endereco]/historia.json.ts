/** Dados da história de cada município, baixados quando a pessoa o escolhe na página inicial. */
import type { APIRoute, GetStaticPaths } from "astro";

import { carregarMunicipios } from "../../../dados/carregar";
import { montarHistoriaDoMunicipio } from "../../../historia/municipio_da_historia";

export const getStaticPaths = (() =>
  carregarMunicipios().map((municipio) => ({
    params: { endereco: municipio.municipio.endereco_da_pagina },
    props: { municipio },
  }))) satisfies GetStaticPaths;

export const GET: APIRoute = ({ props, params }) =>
  new Response(JSON.stringify(montarHistoriaDoMunicipio(props.municipio, String(params.endereco))), {
    headers: { "Content-Type": "application/json; charset=utf-8" },
  });
