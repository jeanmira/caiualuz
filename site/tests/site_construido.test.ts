/**
 * Testes do site já construído (pasta dist), sem navegador.
 *
 * Execute "npm run build" antes. Conferem que o mapa chega pronto no HTML:
 * todos os municípios, cada um com a cor que os dados pedem e com o link para
 * a sua página.
 */
import assert from "node:assert/strict";
import { existsSync, readFileSync } from "node:fs";
import path from "node:path";
import test from "node:test";

import { listarJavaScriptDaPagina, medirJavaScriptComprimido } from "./medidas_do_site.ts";

import { montarAvisoDosMesesSemDados } from "../src/dados/meses_sem_dados.ts";
import type { DadosDasDistribuidoras, DadosDoMunicipio, Mapa, Metadados } from "../src/dados/tipos.ts";
import { montarCoresDasFaixas } from "../src/mapa/cores.ts";
import { QUANTIDADE_DE_FAIXAS } from "../src/mapa/dados_do_mapa.ts";
import { encontrarFaixa } from "../src/mapa/faixas.ts";
import type { DadosDoMapa, FormaDoConjunto } from "../src/mapa/tipos.ts";

const PASTA_DO_SITE = path.resolve("dist");
const PASTA_DOS_DADOS = path.resolve("..", "data", "processed");
const LIMITE_DE_JAVASCRIPT_COMPRIMIDO_EM_BYTES = 90_000;

const paginaInicial = readFileSync(path.join(PASTA_DO_SITE, "index.html"), "utf-8");
const mapa = JSON.parse(readFileSync(path.join(PASTA_DOS_DADOS, "mapa.json"), "utf-8")) as Mapa;
const dadosDoMapa = JSON.parse(
  readFileSync(path.join(PASTA_DO_SITE, "mapa", "dados.json"), "utf-8"),
) as DadosDoMapa;

interface FormaNoHtml {
  chave: string;
  faixa: number | null;
  endereco: string;
  rotulo: string;
}

function listarFormasDoMapa(): FormaNoHtml[] {
  const marcacoes = paginaInicial.match(/<a\b[^>]*class="forma[^>]*>/g) ?? [];
  return marcacoes.map((marcacao) => {
    const lerAtributo = (nome: string) => new RegExp(`${nome}="([^"]*)"`).exec(marcacao)?.[1] ?? "";
    const faixa = /faixa-(\d)/.exec(lerAtributo("class"))?.[1];
    return {
      chave: lerAtributo("data-chave"),
      faixa: faixa === undefined ? null : Number(faixa),
      endereco: lerAtributo("href"),
      rotulo: lerAtributo("aria-label"),
    };
  });
}

test("o SVG da página inicial tem todos os municípios do estado, uma vez cada", () => {
  const chavesNoHtml = listarFormasDoMapa().map((forma) => forma.chave);
  const codigosNosDados = mapa.municipios.map((municipio) => municipio.codigo_ibge);

  assert.equal(chavesNoHtml.length, new Set(chavesNoHtml).size);
  assert.deepEqual(chavesNoHtml.toSorted(), codigosNosDados.toSorted());
  assert.equal(chavesNoHtml.length + mapa.municipios_sem_dados.length, 399);
});

test("a cor de cada município bate com o valor dele no arquivo do pipeline", () => {
  const indicador = dadosDoMapa.camadas.municipios.indicadores[0];
  const anoInicial = dadosDoMapa.anos[dadosDoMapa.posicaoDoAnoInicial];
  const formaPorChave = new Map(listarFormasDoMapa().map((forma) => [forma.chave, forma]));

  for (const municipio of mapa.municipios) {
    const valorNoPipeline =
      municipio.indicadores_por_ano.find((linha) => linha.ano === anoInicial)
        ?.interrupcoes_por_mil_unidades_consumidoras ?? null;
    const valorArredondado = valorNoPipeline === null ? null : Math.round(valorNoPipeline);

    assert.equal(
      formaPorChave.get(municipio.codigo_ibge)?.faixa,
      encontrarFaixa(valorArredondado, indicador.limites),
      `cor errada em ${municipio.nome}`,
    );
  }
});

test("municípios com valor maior nunca ficam em faixa mais clara", () => {
  const camada = dadosDoMapa.camadas.municipios;
  const formaPorChave = new Map(listarFormasDoMapa().map((forma) => [forma.chave, forma]));
  const pares = camada.itens
    .map((item) => ({
      valor: item.valores[0][dadosDoMapa.posicaoDoAnoInicial],
      faixa: formaPorChave.get(item.chave)?.faixa ?? null,
    }))
    .filter((par): par is { valor: number; faixa: number } => par.valor !== null)
    .toSorted((primeiro, segundo) => primeiro.valor - segundo.valor);

  for (let posicao = 1; posicao < pares.length; posicao += 1) {
    assert.ok(pares[posicao].faixa >= pares[posicao - 1].faixa);
  }
  assert.equal(new Set(pares.map((par) => par.faixa)).size, QUANTIDADE_DE_FAIXAS);
});

test("as cores declaradas no HTML são as da escala do mapa", () => {
  const cores = montarCoresDasFaixas(QUANTIDADE_DE_FAIXAS);
  const declaracao = cores.map((cor, posicao) => `--faixa-${posicao}:${cor}`).join(";");

  assert.ok(paginaInicial.includes(`.mapa-interativo{${declaracao}}`));
});

test("cada município do mapa é um link para uma página que existe", () => {
  for (const forma of listarFormasDoMapa()) {
    assert.match(forma.endereco, /^\/.*municipio\/[a-z0-9-]+\/$/);
    const pasta = forma.endereco.slice(forma.endereco.indexOf("municipio/"));
    assert.ok(existsSync(path.join(PASTA_DO_SITE, pasta, "index.html")), forma.endereco);
  }
});

test("cada município tem rótulo para leitor de tela com o nome e o valor", () => {
  const nomePorChave = new Map(mapa.municipios.map((municipio) => [municipio.codigo_ibge, municipio.nome]));

  for (const forma of listarFormasDoMapa()) {
    const nome = nomePorChave.get(forma.chave) ?? "";
    assert.ok(forma.rotulo.startsWith(`${nome}: `), forma.rotulo);
    assert.match(forma.rotulo, /Interrupções, por mil unidades consumidoras, em \d{4}/);
  }
});

test("a tabela abaixo do mapa tem uma linha por município", () => {
  const tabela = /<table data-tabela[\s\S]*?<\/table>/.exec(paginaInicial)?.[0] ?? "";

  assert.equal((tabela.match(/<th scope="row"/g) ?? []).length, mapa.municipios.length);
});

test("a página inicial só carrega JavaScript de arquivo do próprio site, sem script embutido", () => {
  const scripts = paginaInicial.match(/<script\b[^>]*>/g) ?? [];

  assert.ok(scripts.length >= 1);
  for (const script of scripts) {
    assert.match(script, /^<script type="module" src="\/[^"]*_astro\/[^"]+\.js">$/);
  }
  assert.match(paginaInicial, /Content-Security-Policy" content="default-src 'none'; script-src 'self';/);
});

test("o JavaScript da página inicial fica dentro do limite, comprimido", () => {
  const tamanhoComprimido = medirJavaScriptComprimido(paginaInicial);

  assert.ok(tamanhoComprimido > 0);
  assert.ok(
    tamanhoComprimido <= LIMITE_DE_JAVASCRIPT_COMPRIMIDO_EM_BYTES,
    `JavaScript comprimido: ${tamanhoComprimido} bytes`,
  );
});

test("as páginas de leitura não carregam o GSAP nem o mapa", () => {
  for (const pagina of ["metodologia", "seus-direitos", "sobre"]) {
    const html = readFileSync(path.join(PASTA_DO_SITE, pagina, "index.html"), "utf-8");
    assert.equal(listarJavaScriptDaPagina(html).length, 0, pagina);
    assert.match(html, /<script src="\/tema\.js"><\/script>/, pagina);
  }
});

test("o mapa da história tem todos os municípios, colorido, e os conjuntos acima do limite", () => {
  const historia = /<section\s+class="historia"[\s\S]*?<\/section>/.exec(paginaInicial)?.[0] ?? "";
  const ranking = JSON.parse(
    readFileSync(path.join(PASTA_DOS_DADOS, "ranking_de_conjuntos.json"), "utf-8"),
  ) as { conjuntos: { razao_de_dec: number }[] };
  const acimaDoLimite = ranking.conjuntos.filter((conjunto) => conjunto.razao_de_dec > 1).length;
  const blocoDosConjuntos = /data-conjuntos-acima-do-limite[\s\S]*?<\/g>/.exec(historia)?.[0] ?? "";
  const classes = [...historia.matchAll(/class="municipio-da-historia ([^"]+)"/g)].map((encontrado) => encontrado[1]);

  assert.equal(classes.length, mapa.municipios.length);
  assert.ok(classes.every((classe) => /^(faixa-\d|sem-dado)$/.test(classe)));
  assert.equal((blocoDosConjuntos.match(/<path /g) ?? []).length, acimaDoLimite);
  assert.ok(historia.includes(`${acimaDoLimite}</span> dos 167 conjuntos acima do limite`));
});

test("a descrição longa dos mapas e gráficos da página inicial não vira dica do navegador", () => {
  // Um <title> dentro do SVG aparece como dica ao passar o mouse; a descrição
  // para leitor de tela vai num <desc> ligado por aria-labelledby.
  for (const seletor of ["data-desenho-da-historia", "descricao-do-grafico-do-clima"]) {
    const svg = new RegExp(`<svg[^>]*${seletor}[\\s\\S]*?</svg>`).exec(paginaInicial)?.[0] ?? "";
    assert.ok(svg, seletor);
    assert.doesNotMatch(svg, /<title\b/, seletor);
    const idDaDescricao = /aria-labelledby="([^"]+)"/.exec(svg)?.[1] ?? "";
    assert.notEqual(idDaDescricao, "", `${seletor} sem aria-labelledby`);
    assert.match(svg, new RegExp(`<desc id="${idDaDescricao}"[^>]*>[^<]{20,}`), seletor);
  }
});

test("a página inicial não conta a história de Toledo: só a pessoa escolhe o município", () => {
  const semListasNemExplorador = paginaInicial
    .replace(/<datalist[\s\S]*?<\/datalist>/g, "")
    .replace(/<details class="lista-de-municipios[\s\S]*?<\/details>/g, "")
    .replace(/<section class="explore[\s\S]*?<\/section>/, "")
    .replace(/<svg[\s\S]*?<\/svg>/g, "");

  assert.doesNotMatch(semListasNemExplorador.replace(/<[^>]+>/g, " "), /Toledo/);
});

test("nenhuma figura ou tabela mostra 2026 ao lado de outros anos sem o aviso de ano parcial", () => {
  const paginas = ["index.html", "clima/index.html", "municipio/toledo/index.html", "municipio/curitiba/index.html"];
  for (const pagina of paginas) {
    const html = readFileSync(path.join(PASTA_DO_SITE, pagina), "utf-8");
    for (const bloco of html.match(/<(figure|table)\b[\s\S]*?<\/\1>/g) ?? []) {
      // Datas como "dados de 12/11/2026" dizem quando a fonte foi atualizada, não são um ano da série.
      const texto = bloco
        .replace(/<style[\s\S]*?<\/style>/g, " ")
        .replace(/<[^>]+>/g, " ")
        .replace(/\d{2}\/\d{2}\/\d{4}/g, " ")
        // Números de autos de infração, como "0036/2026-SFT", também não são anos da série.
        .replace(/\d{4}\/\d{4}-[A-Z-]+/g, " ");
      const temOutroAno = /\b20(1\d|2[0-5])\b/.test(texto);
      if (!/\b2026\b/.test(texto) || !temOutroAno) continue;
      assert.match(texto, /ano parcial/, `${pagina}: bloco com 2026 sem aviso: ${texto.slice(0, 120)}`);
    }
  }
});

test("os gráficos de interrupções por ano marcam 2026 como formato novo da ANEEL", () => {
  const html = readFileSync(path.join(PASTA_DO_SITE, "municipio/toledo/index.html"), "utf-8");
  const figuras = (html.match(/<figure\b[\s\S]*?<\/figure>/g) ?? []).filter((figura) =>
    figura.includes("Interrupções de energia elétrica nas redes de distribuição"),
  );

  assert.ok(figuras.length >= 2);
  for (const figura of figuras.filter((figura) => figura.includes(">2026<"))) {
    assert.ok(figura.includes("ano parcial, formato novo da ANEEL, não comparável aos anteriores"));
    assert.match(figura, /class="coluna coluna-separada"/);
  }
});

test("o número da abertura soma só os anos completos do formato antigo", () => {
  const distribuidoras = JSON.parse(
    readFileSync(path.join(PASTA_DOS_DADOS, "distribuidoras.json"), "utf-8"),
  ) as { interrupcoes_por_ano: { ano: number; quantidade: number }[] };
  const total = distribuidoras.interrupcoes_por_ano
    .filter((linha) => linha.ano < 2026)
    .reduce((soma, linha) => soma + linha.quantidade, 0);

  assert.ok(paginaInicial.includes(`>${total.toLocaleString("pt-BR")}</p>`));
});

test("toda forma da camada de conjuntos tem dados para pintar", () => {
  const formas = JSON.parse(
    readFileSync(path.join(PASTA_DO_SITE, "mapa", "conjuntos.json"), "utf-8"),
  ) as FormaDoConjunto[];
  const chavesComDados = new Set(dadosDoMapa.camadas.conjuntos.itens.map((item) => item.chave));

  for (const forma of formas) assert.ok(chavesComDados.has(forma.chave), forma.chave);
});

/** Aviso esperado a partir dos dados de hoje: se a ANEEL publicar um mês que faltava, ele muda sozinho. */
function montarAvisoEsperado(siglas?: string[], ano?: number): string | null {
  const dados = JSON.parse(readFileSync(path.join(PASTA_DOS_DADOS, "distribuidoras.json"), "utf-8")) as DadosDasDistribuidoras;
  return montarAvisoDosMesesSemDados(
    dados.meses_sem_interrupcoes_no_arquivo,
    dados.distribuidoras,
    siglas && new Set(siglas),
    ano,
  );
}

/** Com o aviso nos dados, a página o traz inteiro; sem ele, nenhum aviso de mês que falta. */
function conferirAviso(html: string, esperado: string | null): void {
  const texto = html.replace(/\s+/g, " ");
  if (esperado) assert.ok(texto.includes(esperado), esperado);
  else assert.doesNotMatch(texto, /Os arquivos da ANEEL não trazem/);
}

test("os meses que faltam nos arquivos aparecem na inicial, na metodologia e em cada município", () => {
  conferirAviso(paginaInicial, montarAvisoEsperado());
  conferirAviso(lerPagina("metodologia", "index.html"), montarAvisoEsperado());
  conferirAviso(lerPagina("municipio", "toledo", "index.html"), montarAvisoEsperado(["COPEL-DIS"]));
  conferirAviso(lerPagina("municipio", "campo-largo", "index.html"), montarAvisoEsperado(["COCEL"]));
});

test("as páginas de clima dizem que 2026 fica fora da comparação", () => {
  const paginaDoClima = readFileSync(path.join(PASTA_DO_SITE, "clima", "index.html"), "utf-8");
  const paginaDeToledo = readFileSync(path.join(PASTA_DO_SITE, "municipio", "toledo", "index.html"), "utf-8");

  for (const pagina of [paginaInicial, paginaDoClima, paginaDeToledo]) {
    assert.match(pagina, /As interrupções de 2026 em diante ficam fora desta comparação/);
    assert.match(pagina, /31\/12\/2025/);
  }
});

test("a página de um município com conjunto criado depois de 2020 avisa a quebra da série ou o antecessor", () => {
  const paginaDeGuarapuava = readFileSync(path.join(PASTA_DO_SITE, "municipio", "guarapuava", "index.html"), "utf-8");
  const paginaDeToledo = readFileSync(path.join(PASTA_DO_SITE, "municipio", "toledo", "index.html"), "utf-8");

  assert.match(paginaDeGuarapuava, /Os conjuntos Guarapuava \(desde 2022\)[^<]*não os incluem/);
  const paginaDeCampoBonito = readFileSync(path.join(PASTA_DO_SITE, "municipio", "campo-bonito", "index.html"), "utf-8");
  // Campo Bonito só tem o conjunto novo: os anos anteriores vêm do antecessor ligado pela ANEEL.
  assert.match(
    paginaDeCampoBonito,
    /O conjunto Pinheiros \(desde 2022\) só aparece[^<]*vêm do conjunto Pinheiros \(até 12\/2021\)/,
  );
  assert.doesNotMatch(paginaDeToledo, /só aparecem? nos dados da ANEEL a partir/);
});

test("a metodologia declara o recorte de distribuidoras e os limites conhecidos da análise", () => {
  const metodologia = readFileSync(path.join(PASTA_DO_SITE, "metodologia", "index.html"), "utf-8");

  assert.doesNotMatch(metodologia, /todas as distribuidoras com concessão/);
  assert.doesNotMatch(paginaInicial, /todas as distribuidoras com concessão/);
  for (const trecho of [
    "CELESC, CERAL-DIS e CASTRO-DIS",
    "municípios homônimos de Santa Catarina",
    "sem clima severo registrado",
    "não varia o mínimo\\s+de horas medidas",
  ]) {
    assert.match(metodologia, new RegExp(trecho), trecho);
  }
});

test("a política de segurança da meta e a do _headers são a mesma, sem script embutido nem eval", () => {
  const cabecalhos = readFileSync(path.join(PASTA_DO_SITE, "_headers"), "utf-8");
  const politicaDosCabecalhos = /Content-Security-Policy: (.+)/.exec(cabecalhos)?.[1] ?? "";
  const politicaDaMeta = /http-equiv="Content-Security-Policy" content="([^"]+)"/.exec(paginaInicial)?.[1] ?? "";

  // frame-ancestors só vale em cabeçalho; na meta o navegador ignora.
  assert.equal(politicaDosCabecalhos.replace(/; frame-ancestors 'none'$/, ""), politicaDaMeta);
  assert.match(politicaDaMeta, /script-src 'self';/);
  assert.doesNotMatch(politicaDaMeta, /unsafe-eval|script-src[^;]*unsafe-inline/);
  for (const cabecalho of ["X-Content-Type-Options: nosniff", "Permissions-Policy:", "Cross-Origin-Opener-Policy: same-origin"]) {
    assert.ok(cabecalhos.includes(cabecalho), cabecalho);
  }
});

function lerPagina(...partes: string[]): string {
  return readFileSync(path.join(PASTA_DO_SITE, ...partes), "utf-8");
}

/** Trecho da página entre um título e o título seguinte, sem marcação. */
function lerTextoDaSecao(html: string, titulo: RegExp): string {
  const inicio = html.search(titulo);
  assert.ok(inicio >= 0, `título não encontrado: ${titulo}`);
  const trecho = html.slice(inicio);
  const fim = trecho.slice(1).search(/<h[23]\b/);
  return (fim < 0 ? trecho : trecho.slice(0, fim + 1)).replace(/<[^>]+>/g, " ").replace(/\s+/g, " ");
}

test("os gráficos de duração e de causa avisam o mês que falta no ano deles", () => {
  const paginaDeToledo = lerPagina("municipio", "toledo", "index.html");

  const aviso = montarAvisoEsperado(["COPEL-DIS"], 2025);
  for (const titulo of [/<h3[^>]*>Duração das interrupções em 2025/, /<h3[^>]*>Causa registrada das interrupções em 2025/]) {
    conferirAviso(lerTextoDaSecao(paginaDeToledo, titulo), aviso);
  }
});

test("a tabela de clima por ano marca 2026 como fora da análise de clima", () => {
  const secao = lerTextoDaSecao(
    lerPagina("municipio", "toledo", "index.html"),
    /<h3[^>]*>Total de interrupções não programadas no período/,
  );

  assert.match(secao, /2026 \([^)]*fora da análise de clima\)/);
  assert.doesNotMatch(secao, /2025 \([^)]*fora da análise/);
});

test("as fontes da história da página inicial incluem o INMET", () => {
  const fontes = /<p[^>]*id="fontes-da-historia"[\s\S]*?<\/p>/.exec(paginaInicial)?.[0] ?? "";

  assert.match(fontes, /INMET/);
});

test("a parcela de cada conjunto diz desde quando é contada, na página e na história do município", () => {
  const historia = JSON.parse(lerPagina("municipio", "toledo", "historia.json")) as { conjuntos: { parcela: string }[] };

  assert.match(lerPagina("municipio", "toledo", "index.html").replace(/\s+/g, " "), /registradas em Toledo desde 2026/);
  assert.ok(historia.conjuntos.length > 0);
  for (const conjunto of historia.conjuntos) {
    assert.match(conjunto.parcela, /% das interrupções registradas no município desde 2026$/);
  }
});

test("a quantidade de conjuntos de cada distribuidora diz o período dos dados", () => {
  assert.match(
    paginaInicial.replace(/\s+/g, " "),
    /Copel Distribuição: 178 conjuntos com dados entre 2020 e 2026/,
  );
});

test("o aviso dos tipos de compensação fica junto do gráfico e da tabela de compensações", () => {
  const aviso = /os totais de anos diferentes não são diretamente comparáveis/;

  assert.match(lerTextoDaSecao(paginaInicial, /<h2[^>]*>Compensações pagas aos consumidores, por ano/), aviso);
  assert.match(
    lerTextoDaSecao(lerPagina("municipio", "toledo", "index.html"), /<h3[^>]*>Compensações pagas aos consumidores do conjunto/),
    aviso,
  );
});

test("nenhum município abaixo da cobertura mínima mostra número no mapa nem na própria página", () => {
  const { limiares_de_clima: limiares } = JSON.parse(
    readFileSync(path.join(PASTA_DOS_DADOS, "metadados.json"), "utf-8"),
  ) as Metadados;
  const valorNoMapa = new Map(dadosDoMapa.camadas.municipios.itens.map((item) => [item.chave, item.valores[2]]));
  let conferidos = 0;

  for (const { endereco_da_pagina: endereco, codigo_ibge: codigo } of mapa.municipios) {
    const dados = JSON.parse(
      readFileSync(path.join(PASTA_DOS_DADOS, "municipios", `${endereco}.json`), "utf-8"),
    ) as DadosDoMunicipio;
    const fora = dados.clima.cobertura_por_ano.filter((linha) => linha.cobertura < limiares.cobertura_minima_por_ano);
    if (fora.length === 0) continue;
    const pagina = lerPagina("municipio", endereco, "index.html").replace(/\s+/g, " ");
    assert.match(pagina, /data-anos-sem-cobertura/, endereco);
    for (const { ano } of fora) {
      conferidos += 1;
      assert.equal(valorNoMapa.get(codigo)?.[dadosDoMapa.anos.indexOf(ano)], null, `${endereco} ${ano}`);
      // Na tabela por ano, a linha só diz a cobertura; as células de números ficam vazias.
      assert.match(pagina, new RegExp(`<td>${ano}(?: \\([^<]*\\))?</td><td>sem dado: \\d+% dos dias medidos</td>(?:<td></td>){5}`), `${endereco} ${ano}`);
    }
  }
  assert.ok(conferidos > 0);
});

test("a metodologia traz a tabela das coberturas e diz que a conclusão do estado se mantém", () => {
  const metodologia = lerPagina("metodologia", "index.html").replace(/\s+/g, " ");

  assert.match(metodologia, /data-tabela-da-cobertura/);
  for (const corte of ["sem exigência", "50% (em uso)", "70%", "80%"]) assert.ok(metodologia.includes(corte), corte);
  assert.match(metodologia, /A conclusão do estado é a mesma em todas/);
});

test("a série anual de um município com conjuntos novos marca a quebra; a dos outros, não", () => {
  assert.match(lerPagina("municipio", "ribeirao-claro", "index.html"), /class="quebra-da-serie"/);
  assert.doesNotMatch(lerPagina("municipio", "toledo", "index.html"), /class="quebra-da-serie"/);
});
