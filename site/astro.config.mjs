import { defineConfig } from "astro/config";

// O endereço e o caminho base podem vir do ambiente; por padrão, o site roda
// localmente na raiz (http://localhost:4321/).
export default defineConfig({
  site: process.env.ENDERECO_DO_SITE ?? "http://localhost:4321",
  base: process.env.CAMINHO_BASE ?? "/",
  trailingSlash: "always",
  build: {
    // O CSS é pequeno; embuti-lo no HTML economiza uma requisição no 4G.
    inlineStylesheets: "always",
  },
});
