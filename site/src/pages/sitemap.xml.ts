/** Mapa do site para mecanismos de busca, gerado na construção. */

import type { APIRoute } from "astro";

import { PAGINAS_DO_MENU, PAGINAS_DO_RODAPE } from "../configuracao_do_site";
import { carregarMetadados, carregarMunicipios } from "../dados/carregar";
import { enderecoDoMunicipio, montarEndereco } from "../enderecos";

export const GET: APIRoute = ({ site }) => {
  const dataDaUltimaAtualizacao = carregarMetadados().gerado_em;
  const caminhos = [
    ...[...PAGINAS_DO_MENU, ...PAGINAS_DO_RODAPE].map((pagina) => montarEndereco(pagina.caminho)),
    ...carregarMunicipios().map((dados) => enderecoDoMunicipio(dados.municipio.endereco_da_pagina)),
  ];
  const entradas = caminhos
    .map(
      (caminho) =>
        `<url><loc>${new URL(caminho, site).href}</loc><lastmod>${dataDaUltimaAtualizacao}</lastmod></url>`,
    )
    .join("");
  const conteudo =
    '<?xml version="1.0" encoding="UTF-8"?>' +
    `<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">${entradas}</urlset>`;
  return new Response(conteudo, { headers: { "Content-Type": "application/xml" } });
};
