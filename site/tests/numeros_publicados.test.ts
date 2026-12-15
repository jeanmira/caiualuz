/**
 * Os números escritos à mão no README e nos registros de decisão precisam bater
 * com os dados processados. Quando o pipeline mudar um número, este teste
 * acusa o texto que ficou para trás (nunca o contrário: o texto segue os dados).
 */
import assert from "node:assert/strict";
import { existsSync, readdirSync, readFileSync } from "node:fs";
import path from "node:path";
import test from "node:test";

import { medirJavaScriptComprimido } from "./medidas_do_site.ts";

const RAIZ = path.resolve("..");
const lerJson = <Tipo>(arquivo: string) =>
  JSON.parse(readFileSync(path.join(RAIZ, "data", "processed", arquivo), "utf-8")) as Tipo;
const lerTexto = (arquivo: string) => readFileSync(path.join(RAIZ, arquivo), "utf-8");

interface LinhaDeSensibilidade {
  razao_ajustada: number;
  percentual_em_tempo_bom: number;
}

const ranking = lerJson<{ conjuntos: { razao_de_dec: number }[] }>("ranking_de_conjuntos.json");
const metadados = lerJson<{ quantidade_de_municipios: number; distribuidoras: unknown[] }>("metadados.json");
const toledo = lerJson<{
  clima: { dias_sem_dado_so_com_a_estacao_mais_proxima: number; resumo: { tipo_de_dia: string; dias: number }[] };
}>("municipios/toledo.json");
const climaDoEstado = lerJson<{
  sensibilidade: LinhaDeSensibilidade[];
  sensibilidade_da_cobertura: { pares_de_municipio_e_ano: number; razao_ajustada: number }[];
}>("clima_do_estado.json");
const readme = lerTexto("README.md");
const decisaoDoClima = lerTexto("docs/adr/0007-clima-com-estacoes-de-reserva.md");

const formatarUmaCasa = (valor: number) => valor.toFixed(1).replace(".", ",");

test("o README cita o número de municípios e de conjuntos acima do limite que estão nos dados", () => {
  const acimaDoLimite = ranking.conjuntos.filter((conjunto) => conjunto.razao_de_dec > 1).length;

  assert.ok(readme.includes(`${metadados.quantidade_de_municipios} municípios`));
  assert.ok(readme.includes(`${acimaDoLimite} conjuntos elétricos acima do limite de DEC`));
  assert.equal(metadados.distribuidoras.length, 5);
});

test("os dias sem medição de Toledo citados no README e no registro de decisão batem com os dados", () => {
  const soComAMaisProxima = toledo.clima.dias_sem_dado_so_com_a_estacao_mais_proxima;
  const comAsSeguintes = toledo.clima.resumo.find((linha) => linha.tipo_de_dia === "sem_dado_meteorologico")?.dias;

  assert.ok(readme.includes(`ficou ${soComAMaisProxima} dias sem medir`));
  assert.ok(decisaoDoClima.includes(`passam de ${soComAMaisProxima} para ${comAsSeguintes}`));
});

test("a faixa da análise de sensibilidade citada no registro de decisão bate com os dados", () => {
  const razoes = climaDoEstado.sensibilidade.map((linha) => linha.razao_ajustada);
  const percentuais = climaDoEstado.sensibilidade.map((linha) => linha.percentual_em_tempo_bom);

  assert.ok(
    decisaoDoClima.includes(`de ${formatarUmaCasa(Math.min(...razoes))} a ${formatarUmaCasa(Math.max(...razoes))} vezes`),
  );
  assert.ok(
    decisaoDoClima.includes(`de ${Math.round(Math.min(...percentuais))}% a ${Math.round(Math.max(...percentuais))}%`),
  );
});

test("a verificação dos dados no README cita os números do relatório e os cortes de cobertura dos dados", () => {
  const comparados = /## O que foi comparado \(([\d.]+) valores\)/.exec(lerTexto("docs/verificacao/comparacao.md"))?.[1];
  const razoes = climaDoEstado.sensibilidade.map((linha) => linha.razao_ajustada);

  assert.ok(comparados && readme.includes(`**${comparados}, com 0 divergências**`));
  assert.deepEqual(lerJson("../../docs/verificacao/resultados/divergencias.json"), []);
  for (const linha of climaDoEstado.sensibilidade_da_cobertura) {
    const pares = linha.pares_de_municipio_e_ano.toLocaleString("pt-BR");
    assert.ok(readme.includes(`| ${pares} | ${linha.razao_ajustada.toFixed(2).replace(".", ",")} |`), pares);
  }
  assert.ok(
    readme.includes(`a razão vai de ${formatarUmaCasa(Math.min(...razoes))} a ${formatarUmaCasa(Math.max(...razoes))}`),
  );
});

test("o JavaScript da página inicial citado no README é o medido no site construído", { skip: !existsSync(path.resolve("dist")) }, () => {
  const quilobytes = Math.round(medirJavaScriptComprimido(readFileSync(path.resolve("dist", "index.html"), "utf-8")) / 1000);

  assert.ok(readme.includes(`a inicial carrega ${quilobytes} kB comprimidos`), `README: ${quilobytes} kB`);
  assert.ok(readme.includes(`| JavaScript da página inicial (comprimido) | ${quilobytes} kB`), `tabela: ${quilobytes} kB`);
});

test("a quantidade de páginas citada no README é a do site construído", { skip: !existsSync(path.resolve("dist")) }, () => {
  const paginas = readdirSync(path.resolve("dist"), { recursive: true }).filter((arquivo) => String(arquivo).endsWith(".html")).length;
  const citadas = [...readme.matchAll(/(\d+) páginas (?:a cada push|em site\/dist)/g)].map(([, quantidade]) => Number(quantidade));

  assert.deepEqual(citadas, [paginas, paginas]);
});

test("a quantidade de páginas conferidas pelo axe citada no README é a do teste", () => {
  const teste = readFileSync(path.resolve("tests", "acessibilidade.test.ts"), "utf-8");
  const lista = /for \(const endereco of \[([^\]]+)\]/.exec(teste)?.[1].split(",") ?? [];

  assert.ok(lista.length > 0);
  assert.ok(readme.includes(`WCAG 2.2 A e AA em ${lista.length} páginas`), `o teste confere ${lista.length} páginas`);
});
