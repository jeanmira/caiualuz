import assert from "node:assert/strict";
import { mkdirSync, mkdtempSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";
import test from "node:test";

import {
  classificarResposta,
  resolverEnderecoInterno,
  verificarLinksInternos,
} from "../scripts/verificar_links.mjs";

function criarSiteDeExemplo(paginas: Record<string, string>): string {
  const pasta = mkdtempSync(path.join(tmpdir(), "site-de-exemplo-"));
  for (const [arquivo, html] of Object.entries(paginas)) {
    mkdirSync(path.dirname(path.join(pasta, arquivo)), { recursive: true });
    writeFileSync(path.join(pasta, arquivo), html);
  }
  return pasta;
}

test("acusa link para página inexistente e para trecho que não existe na página", () => {
  const pasta = criarSiteDeExemplo({
    "index.html": '<a href="/sobre/">Sobre</a> <a href="/ranking/">Ranking</a> <a href="/sobre/#equipe">Equipe</a>',
    "sobre/index.html": '<h1 id="sobre">Sobre</h1>',
  });

  assert.deepEqual(verificarLinksInternos(pasta), [
    "index.html: link para /ranking/, que não existe",
    "index.html: link para /sobre/#equipe, sem o trecho #equipe na página",
  ]);
});

test("aceita links relativos, âncoras existentes e ignora endereços externos e mailto", () => {
  const pasta = criarSiteDeExemplo({
    "index.html": '<a href="sobre/#sobre">x</a> <a href="https://exemplo.org/x">y</a> <a href="mailto:a@b.c">z</a>',
    "sobre/index.html": '<h1 id="sobre">Sobre</h1><a href="../">Início</a>',
  });

  assert.deepEqual(verificarLinksInternos(pasta), []);
});

test("resolve endereços internos e deixa de fora os externos", () => {
  assert.deepEqual(resolverEnderecoInterno("/municipio/toledo/#clima", "index.html"), {
    arquivo: "municipio/toledo/index.html",
    ancora: "clima",
  });
  assert.equal(resolverEnderecoInterno("https://www.gov.br/aneel", "index.html"), null);
});

test("só 404 e 410 reprovam um link externo; demora e recusa viram aviso", () => {
  assert.equal(classificarResposta(200), "ok");
  assert.equal(classificarResposta(301), "ok");
  assert.equal(classificarResposta(404), "erro");
  assert.equal(classificarResposta(410), "erro");
  assert.equal(classificarResposta(403), "aviso");
  assert.equal(classificarResposta(503), "aviso");
  assert.equal(classificarResposta(null), "aviso");
});

test("com caminho base, o prefixo sai antes de procurar o arquivo em dist", () => {
  const pasta = criarSiteDeExemplo({
    "index.html": '<a href="/caiualuz/sobre/">Sobre</a>',
    "sobre/index.html": "<h1>Sobre</h1>",
  });

  assert.deepEqual(verificarLinksInternos(pasta, "/caiualuz"), []);
});

test("endereços dentro de script e estilo embutidos não são tratados como links", () => {
  const pasta = criarSiteDeExemplo({
    "index.html": '<script>const modelo = \' href="/nao-existe/"\';</script><style>a{} </style><a href="/">x</a>',
  });

  assert.deepEqual(verificarLinksInternos(pasta), []);
});

test("endereço com codificação inválida vira problema relatado, sem interromper a verificação", () => {
  const pasta = criarSiteDeExemplo({ "index.html": '<a href="/%E0%A4%A/">x</a> <a href="/falta/">y</a>' });

  assert.deepEqual(verificarLinksInternos(pasta), [
    "index.html: link para /%E0%A4%A/, com codificação inválida",
    "index.html: link para /falta/, que não existe",
  ]);
});
