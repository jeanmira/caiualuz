/** Testes da montagem dos dados compactos, da malha desenhada e dos textos do mapa. */
import assert from "node:assert/strict";
import test from "node:test";

import type { Topology } from "topojson-specification";

import { resumirSensibilidade } from "../src/dados/sensibilidade.ts";
import type { LinhaDeSensibilidade, Mapa } from "../src/dados/tipos.ts";
import { montarDadosDoMapa } from "../src/mapa/dados_do_mapa.ts";
import { montarMotivoDoSemDado, montarNomeDoIndicador, montarNotaDoIndicadorNoAno, montarRotuloAcessivel, montarRotuloDoAno } from "../src/mapa/descricao.ts";
import {
  desenharMalhaDosConjuntos,
  desenharMalhaDosMunicipios,
  LARGURA_DO_MAPA,
} from "../src/mapa/malha.ts";

const INDICADORES_DE_UM_CONJUNTO = {
  dec: 6,
  fec: 4,
  limite_de_dec: 8,
  limite_de_fec: 8,
  razao_de_dec: 0.7549,
  razao_de_fec: 0.5,
  meses_com_dado: 12,
  ano_completo: true,
  consumidores: 1000,
};

const MAPA: Mapa = {
  anos: [2024, 2025, 2026],
  anos_incompletos: [2026],
  ultimo_dia_com_interrupcoes: "2026-09-30",
  municipios_sem_dados: [],
  interrupcoes_fora_das_paginas_por_ano: [],
  municipios: [
    {
      codigo_ibge: "4127700",
      nome: "Toledo",
      endereco_da_pagina: "toledo",
      populacao: 150000,
      conjuntos: ["Concordia", "Toledo"],
      distribuidoras: ["COPEL-DIS"],
      indicadores_por_ano: [
        {
          ano: 2025,
          interrupcoes_por_mil_unidades_consumidoras: 93.96,
          mediana_de_restabelecimento_em_minutos: 159.6,
          percentual_em_tempo_bom: 83.06,
        },
      ],
    },
    {
      codigo_ibge: "4100103",
      nome: "Abatiá",
      endereco_da_pagina: "abatia",
      populacao: 7000,
      conjuntos: ["Bandeirantes"],
      distribuidoras: ["COPEL-DIS"],
      indicadores_por_ano: [],
    },
  ],
  conjuntos: [
    {
      codigo_do_conjunto: 15928,
      nome_do_conjunto: "Toledo",
      sigla_da_distribuidora: "COPEL-DIS",
      municipios_atendidos: ["Toledo", "Ouro Verde do Oeste"],
      indicadores_por_ano: [{ ano: 2025, ...INDICADORES_DE_UM_CONJUNTO }],
    },
    {
      codigo_do_conjunto: 99,
      nome_do_conjunto: "Extinto",
      sigla_da_distribuidora: "COPEL-DIS",
      municipios_atendidos: [],
      indicadores_por_ano: [],
    },
  ],
};

const COBERTURA_MINIMA = 0.5;
const ENDERECOS = {
  doMunicipio: (endereco: string) => `/municipio/${endereco}/`,
  doConjunto: (codigo: number) => (codigo === 15928 ? `/ranking/#conjunto-${codigo}` : null),
};

test("o mapa abre no último ano completo", () => {
  const dados = montarDadosDoMapa(MAPA, ENDERECOS, COBERTURA_MINIMA);

  assert.equal(dados.anos[dados.posicaoDoAnoInicial], 2025);
});

test("os valores são arredondados e ficam na ordem dos anos, com nulo onde não há dado", () => {
  const dados = montarDadosDoMapa(MAPA, ENDERECOS, COBERTURA_MINIMA);

  const toledo = dados.camadas.municipios.itens.find((item) => item.chave === "4127700");

  assert.deepEqual(toledo?.valores, [
    [null, 94, null],
    [null, 160, null],
    [null, 83, null],
  ]);
});

test("os itens ficam em ordem alfabética, ignorando acentos", () => {
  const dados = montarDadosDoMapa(MAPA, ENDERECOS, COBERTURA_MINIMA);

  assert.deepEqual(
    dados.camadas.municipios.itens.map((item) => item.nome),
    ["Abatiá", "Toledo"],
  );
});

test("na camada de conjuntos a razão vira percentual do limite, com faixas fixas", () => {
  const dados = montarDadosDoMapa(MAPA, ENDERECOS, COBERTURA_MINIMA);

  const camada = dados.camadas.conjuntos;
  const toledo = camada.itens.find((item) => item.chave === "15928");

  assert.deepEqual(toledo?.valores[0], [null, 75, null]);
  assert.deepEqual(camada.indicadores[0].limites, [50, 75, 100, 125, 150]);
  assert.equal(camada.indicadores[0].rotulos[2], "75% a 100%");
});

test("conjunto fora do ranking fica sem endereço de página", () => {
  const dados = montarDadosDoMapa(MAPA, ENDERECOS, COBERTURA_MINIMA);

  const enderecos = Object.fromEntries(
    dados.camadas.conjuntos.itens.map((item) => [item.chave, item.endereco]),
  );

  assert.deepEqual(enderecos, { "15928": "/ranking/#conjunto-15928", "99": null });
});

test("o rótulo do ano incompleto diz até quando vão os dados", () => {
  const dados = montarDadosDoMapa(MAPA, ENDERECOS, COBERTURA_MINIMA);

  assert.equal(montarRotuloDoAno(dados, 1), "2025");
  assert.equal(
    montarRotuloDoAno(dados, 2),
    "2026 (ano parcial, formato novo da ANEEL, não comparável aos anteriores (dados até 30/09/2026))",
  );
  assert.equal(montarRotuloDoAno(dados, 2, "conjuntos"), "2026 (ano parcial)");
});

test("o rótulo para leitor de tela traz nome, valor, indicador e ano", () => {
  const dados = montarDadosDoMapa(MAPA, ENDERECOS, COBERTURA_MINIMA);
  const camada = dados.camadas.municipios;
  const toledo = camada.itens[1];

  const rotulo = montarRotuloAcessivel(toledo, camada.indicadores[1], 1, { posicao: 1, ano: 2025, rotulo: "2025" });

  assert.equal(
    rotulo,
    "Toledo: 2 h 40 min. Tempo para a luz voltar, mediana das interrupções não programadas, em 2025.",
  );
});

test("município sem cobertura da estação aparece sem dado, com o motivo, e só no indicador do tempo", () => {
  const { municipios } = montarDadosDoMapa(MAPA, ENDERECOS, COBERTURA_MINIMA).camadas;
  const [interrupcoes, , tempoBom] = municipios.indicadores;
  const abatia = municipios.itens[0];
  const em2025 = { posicao: 1, ano: 2025, rotulo: "2025" };
  const motivo = "a estação do INMET mediu menos de 50% dos dias do ano";

  assert.equal(montarMotivoDoSemDado(tempoBom, null), ` (${motivo})`);
  assert.equal(montarMotivoDoSemDado(tempoBom, 80), "");
  assert.equal(montarMotivoDoSemDado(interrupcoes, null), "");
  assert.ok(montarRotuloAcessivel(abatia, tempoBom, 2, em2025).startsWith(`Abatiá: sem dado (${motivo}).`));
});

test("só o indicador de tempo bom diz que 2026 fica fora da análise de clima", () => {
  const { municipios, conjuntos } = montarDadosDoMapa(MAPA, ENDERECOS, COBERTURA_MINIMA).camadas;
  const [interrupcoes, restabelecimento, tempoBom] = municipios.indicadores;

  assert.equal(montarNotaDoIndicadorNoAno(tempoBom, 2026), "fora da análise de clima");
  assert.equal(
    montarNomeDoIndicador(tempoBom, 2026),
    "Quedas em tempo bom, % das interrupções não programadas (fora da análise de clima)",
  );
  assert.equal(montarNotaDoIndicadorNoAno(tempoBom, 2025), null);
  for (const indicador of [interrupcoes, restabelecimento, ...conjuntos.indicadores]) {
    assert.equal(montarNotaDoIndicadorNoAno(indicador, 2026), null, indicador.titulo);
  }
});

/** Dois municípios quadrados, lado a lado, no formato TopoJSON. */
function montarMalhaDeDoisQuadrados(): Topology {
  return {
    type: "Topology",
    arcs: [
      [[-54, -25], [-54, -24], [-53, -24]],
      [[-53, -24], [-53, -25]],
      [[-53, -25], [-54, -25]],
      [[-53, -24], [-52, -24], [-52, -25], [-53, -25]],
    ],
    objects: {
      municipios: {
        type: "GeometryCollection",
        geometries: [
          { type: "Polygon", arcs: [[0, 1, 2]], properties: { codarea: "4100001" } },
          { type: "Polygon", arcs: [[3, -2]], properties: { codarea: "4100002" } },
        ],
      },
    },
  } as unknown as Topology;
}

function listarNumerosDoDesenho(desenho: string): number[] {
  return (desenho.match(/-?\d+(\.\d+)?/g) ?? []).map(Number);
}

test("a malha dos municípios é desenhada dentro da largura do mapa", () => {
  const malha = desenharMalhaDosMunicipios(montarMalhaDeDoisQuadrados(), "codarea");

  assert.deepEqual(malha.formas.map((forma) => forma.chave).sort(), ["4100001", "4100002"]);
  for (const forma of malha.formas) {
    for (const numero of listarNumerosDoDesenho(forma.desenho)) {
      assert.ok(numero >= 0 && numero <= LARGURA_DO_MAPA, `fora do mapa: ${numero}`);
    }
  }
  assert.ok(malha.formas[0].centroHorizontal !== malha.formas[1].centroHorizontal);
});

test("conjunto com anel no sentido contrário é desenhado no lugar, sem cobrir o mapa", () => {
  const malha = desenharMalhaDosMunicipios(montarMalhaDeDoisQuadrados(), "codarea");
  const anelNoSentidoHorario = [[-53.8, -24.8], [-53.8, -24.2], [-53.2, -24.2], [-53.2, -24.8], [-53.8, -24.8]];
  const conjuntos = {
    type: "FeatureCollection" as const,
    features: [anelNoSentidoHorario, anelNoSentidoHorario.toReversed()].map((anel, posicao) => ({
      type: "Feature" as const,
      properties: { codigo_do_conjunto: posicao + 1 },
      geometry: { type: "MultiPolygon" as const, coordinates: [[anel]] },
    })),
  };

  const formas = desenharMalhaDosConjuntos(conjuntos, malha.projecao, "codigo_do_conjunto");

  assert.equal(formas.length, 2);
  for (const forma of formas) {
    const numeros = listarNumerosDoDesenho(forma.desenho);
    // Os dois quadrados ficam na metade oeste do mapa, longe das bordas.
    assert.ok(Math.min(...numeros) > 50 && Math.max(...numeros) < LARGURA_DO_MAPA / 2);
  }
});

test("sem contornos de conjuntos não há formas a desenhar", () => {
  const malha = desenharMalhaDosMunicipios(montarMalhaDeDoisQuadrados(), "codarea");

  const formas = desenharMalhaDosConjuntos(
    { type: "FeatureCollection", features: [] },
    malha.projecao,
    "codigo_do_conjunto",
  );

  assert.deepEqual(formas, []);
});

function montarLinhaDeSensibilidade(razao: number | null, percentual: number | null) {
  return {
    razao_ajustada: razao,
    percentual_em_tempo_bom: percentual,
  } as LinhaDeSensibilidade;
}

test("a conclusão se mantém quando todas as combinações apontam para o mesmo lado", () => {
  const resumo = resumirSensibilidade([
    montarLinhaDeSensibilidade(2.6, 78),
    montarLinhaDeSensibilidade(3.7, 93),
  ]);

  assert.equal(resumo.menorRazao, 2.6);
  assert.equal(resumo.maiorPercentualEmTempoBom, 93);
  assert.ok(resumo.climaSeveroSempreTemMaisInterrupcoesPorDia);
  assert.ok(resumo.maioriaSempreComecaEmTempoBom);
});

test("a conclusão não se mantém se uma combinação inverte ou fica sem dado", () => {
  const comInversao = resumirSensibilidade([
    montarLinhaDeSensibilidade(2.6, 78),
    montarLinhaDeSensibilidade(0.9, 45),
  ]);
  const comLacuna = resumirSensibilidade([
    montarLinhaDeSensibilidade(2.6, 78),
    montarLinhaDeSensibilidade(null, null),
  ]);

  assert.equal(comInversao.climaSeveroSempreTemMaisInterrupcoesPorDia, false);
  assert.equal(comInversao.maioriaSempreComecaEmTempoBom, false);
  assert.equal(comLacuna.climaSeveroSempreTemMaisInterrupcoesPorDia, false);
});
