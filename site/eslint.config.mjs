// ESLint só para tamanho e complexidade do código do site; os tipos ficam com
// "npm run tipos" (astro check). Os scripts dentro de arquivos .astro ficam de
// fora: são poucos e curtos, e só chamam os módulos de src/, que são conferidos.
import { defineConfig } from "eslint/config";
import tseslint from "typescript-eslint";

// Mesmos limites do Python: até 8 caminhos e 40 linhas por função.
const LIMITES = {
  complexity: ["error", 8],
  "max-lines-per-function": ["error", { max: 40, skipBlankLines: true, skipComments: true, IIFEs: true }],
  "max-depth": ["error", 4],
  "max-params": ["error", 5],
};

// Arquivos que já passavam dos limites quando a regra entrou (14/12/2026).
// Neles a regra só avisa, e "npm run estrutura" aceita no máximo os 19 avisos
// de hoje (--max-warnings): uma função nova acima do limite, mesmo num destes
// arquivos, reprova. Cada refatoração tira um arquivo da lista e baixa o número.
const ARQUIVOS_AINDA_ACIMA_DOS_LIMITES = [
  "scripts/gravar-demonstracao/index.mjs",
  "scripts/gravar-demonstracao/servidor.mjs",
  "scripts/verificar_site.mjs",
  "src/historia/cliente/escolha_do_municipio.ts",
  "src/historia/cliente/interacao_da_historia.ts",
  "src/historia/cliente/mapa_da_historia.ts",
  "src/historia/cliente/pintor_do_mapa.ts",
  "src/historia/municipio_da_historia.ts",
  "src/mapa/cliente/acoes_do_mapa.ts",
  "src/mapa/cliente/camera.ts",
  "src/mapa/cliente/linha_do_tempo.ts",
  "src/mapa/cliente/painel.ts",
  "src/mapa/cliente/serie_anual.ts",
];

const comoAviso = Object.fromEntries(
  Object.entries(LIMITES).map(([regra, [, ...opcoes]]) => [regra, ["warn", ...opcoes]]),
);

export default defineConfig(
  { ignores: ["dist/**", "node_modules/**", ".astro/**"] },
  {
    files: ["src/**/*.ts", "scripts/**/*.{mjs,ts}"],
    extends: [tseslint.configs.base],
    rules: LIMITES,
  },
  { files: ARQUIVOS_AINDA_ACIMA_DOS_LIMITES, rules: comoAviso },
);
