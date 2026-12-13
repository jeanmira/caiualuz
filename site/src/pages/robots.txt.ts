/** Arquivo robots.txt apontando para o mapa do site. */

import type { APIRoute } from "astro";

import { montarEndereco } from "../enderecos";

export const GET: APIRoute = ({ site }) => {
  const enderecoDoMapa = new URL(montarEndereco("/sitemap.xml"), site).href;
  return new Response(`User-agent: *\nAllow: /\nSitemap: ${enderecoDoMapa}\n`, {
    headers: { "Content-Type": "text/plain" },
  });
};
