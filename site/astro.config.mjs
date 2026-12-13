import { defineConfig } from "astro/config";

// O endereço público e o caminho base vêm do ambiente para que o mesmo código
// sirva tanto para o GitHub Pages (https://usuario.github.io/repositorio/)
// quanto para o Cloudflare Pages ou um domínio próprio (caminho base "/").
export default defineConfig({
  site: process.env.ENDERECO_DO_SITE ?? "http://localhost:4321",
  base: process.env.CAMINHO_BASE ?? "/",
  trailingSlash: "always",
  build: {
    // O CSS é pequeno; embuti-lo no HTML economiza uma requisição no 4G.
    inlineStylesheets: "always",
  },
});
