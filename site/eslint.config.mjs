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

export default defineConfig(
  { ignores: ["dist/**", "node_modules/**", ".astro/**"] },
  {
    files: ["src/**/*.ts", "scripts/**/*.{mjs,ts}"],
    extends: [tseslint.configs.base],
    rules: LIMITES,
  },
);
