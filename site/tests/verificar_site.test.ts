import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { readFileSync } from "node:fs";
import path from "node:path";
import test from "node:test";

import { verificarConteudoDaPagina } from "../scripts/verificar_site.mjs";

const AVISOS =
  "<p>Este site é independente e não oficial.</p><p>Contém dados da ANEEL, disponibilizados sob a licença ODbL 1.0.</p>";
const DESCRICAO = '<meta name="description" content="Página de exemplo">';
const FONTE = '<p class="fonte">Fonte: ANEEL, Interrupções (dados de 01/12/2026). Contém dados da ANEEL, disponibilizados sob a licença ODbL 1.0.</p>';

// Os testes leem dist/ (execute "npm run build") e rodam a partir da pasta site/,
// como os outros testes do site construído.
test("uma página construída de verdade não tem problemas", () => {
  const pagina = readFileSync(path.resolve("dist", "metodologia", "index.html"), "utf-8");

  assert.deepEqual(verificarConteudoDaPagina(pagina), []);
});

test("acusa a falta dos avisos, da descrição, da fonte da figura e scripts proibidos", () => {
  const pagina = '<figure><svg></svg></figure><script>alert(1)</script><script src="https://cdn.exemplo/x.js"></script><button onclick="x()">x</button>';

  assert.deepEqual(verificarConteudoDaPagina(pagina), [
    "sem o aviso de independência",
    "sem o aviso da licença ODbL",
    "contém JavaScript embutido",
    "script de fora do site: https://cdn.exemplo/x.js",
    "contém JavaScript em atributo",
    "sem descrição",
    "figura sem fonte ou sem data de atualização",
  ]);
});

test("aceita figura com fonte em outro ponto da página e acusa link interno quebrado", () => {
  const pagina = `${AVISOS}${DESCRICAO}<figure data-fonte-em="fonte-do-mapa"><svg></svg></figure>${FONTE.replace('class="fonte"', 'class="fonte" id="fonte-do-mapa"')}<a href="/pagina-que-nao-existe/">x</a>`;

  assert.deepEqual(verificarConteudoDaPagina(pagina), ["link interno quebrado: /pagina-que-nao-existe/"]);
});

test("acusa palavra grudada em link", () => {
  const pagina = `${AVISOS}${DESCRICAO}<p>Veja o<a href="/ranking/">ranking</a>.</p>`;

  assert.deepEqual(verificarConteudoDaPagina(pagina), ['palavra grudada em link: "oranking"']);
});

test("acusa frase grudada na anterior, mas aceita siglas e itens numerados", () => {
  const grudada = `${AVISOS}${DESCRICAO}<p>Quando começaram.As interrupções</p>`;
  const correta = `${AVISOS}${DESCRICAO}<p>Quando começaram. As da S.A. e o item 1.Alfa</p>`;

  assert.deepEqual(verificarConteudoDaPagina(grudada), ['frase grudada na anterior: "começaram.As"']);
  assert.deepEqual(verificarConteudoDaPagina(correta), []);
});

test("aceita o script do tema e os do pacote que existem; acusa o do pacote que falta", () => {
  const pagina = `${AVISOS}${DESCRICAO}<script src="/tema.js"></script><script type="module" src="/_astro/inexistente.js"></script>`;

  assert.deepEqual(verificarConteudoDaPagina(pagina), ["script ausente: /_astro/inexistente.js"]);
});

test("com caminho base, acusa link interno que não começa por ele", () => {
  // O caminho base é lido do ambiente quando o módulo carrega: por isso o teste roda em outro processo.
  const codigo = `import("./scripts/verificar_site.mjs").then((m) => console.log(JSON.stringify(m.verificarConteudoDaPagina('<a href="/ranking/">x</a>'))))`;
  const execucao = spawnSync(process.execPath, ["-e", codigo], { env: { ...process.env, CAMINHO_BASE: "/caiualuz/" }, encoding: "utf-8" });

  assert.ok(JSON.parse(execucao.stdout).includes("link interno fora do caminho base: /ranking/"), execucao.stderr);
});
