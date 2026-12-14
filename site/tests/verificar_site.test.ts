import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import path from "node:path";
import test from "node:test";

import { verificarConteudoDaPagina } from "../scripts/verificar_site.mjs";

const AVISOS =
  "<p>Este site é independente e não oficial.</p><p>Contém dados da ANEEL, disponibilizados sob a licença ODbL 1.0.</p>";
const DESCRICAO = '<meta name="description" content="Página de exemplo">';
const FONTE = '<p class="fonte">Fonte: ANEEL, Interrupções (dados de 01/12/2026). Contém dados da ANEEL, disponibilizados sob a licença ODbL 1.0.</p>';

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
