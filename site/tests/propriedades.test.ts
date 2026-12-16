/**
 * Testes de propriedade: em vez de exemplos escolhidos, centenas de entradas
 * aleatórias, com as regras que precisam valer para qualquer uma. Cobrem as
 * funções que recebem o texto digitado e as que transformam números em faixas e
 * em texto. Numa falha, o fast-check mostra a menor entrada que quebra a regra.
 */
import assert from "node:assert/strict";
import { test } from "node:test";

import fc from "fast-check";

import { formatarData, formatarDuracao } from "../src/formatacao.ts";
import { listarPorNome, normalizarNome } from "../src/mapa/busca.ts";
import { calcularLimitesDasFaixas, criarEscalaDeFaixas } from "../src/mapa/faixas.ts";

const TEXTO_DIGITADO = fc.string({ unit: "grapheme", maxLength: 30 });
const VALOR_DO_INDICADOR = fc.double({ min: 0, max: 100_000, noNaN: true });

test("normalizar um nome já normalizado não muda nada", () => {
  fc.assert(
    fc.property(TEXTO_DIGITADO, (texto) => {
      const uma = normalizarNome(texto);
      assert.equal(normalizarNome(uma), uma);
    }),
  );
});

test("a busca nunca quebra e só devolve nomes que começam com o texto digitado", () => {
  fc.assert(
    fc.property(TEXTO_DIGITADO, fc.array(TEXTO_DIGITADO), (digitado, nomes) => {
      const itens = nomes.map((nome, posicao) => ({ chave: String(posicao), nome }));
      const procurado = normalizarNome(digitado);
      for (const item of listarPorNome(digitado, itens)) {
        assert.ok(procurado !== "" && normalizarNome(item.nome).startsWith(procurado));
      }
    }),
  );
});

test("todo nome da lista é encontrado quando digitado por inteiro", () => {
  fc.assert(
    fc.property(fc.array(TEXTO_DIGITADO, { minLength: 1 }), (nomes) => {
      const itens = nomes.map((nome, posicao) => ({ chave: String(posicao), nome }));
      for (const item of itens) {
        if (normalizarNome(item.nome) !== "") assert.ok(listarPorNome(item.nome, itens).includes(item));
      }
    }),
  );
});

test("os limites das faixas são crescentes, e um valor maior nunca cai numa faixa menor", () => {
  fc.assert(
    fc.property(
      fc.array(VALOR_DO_INDICADOR, { minLength: 1, maxLength: 60 }),
      fc.integer({ min: 2, max: 8 }),
      fc.constantFrom(1, 5, 10),
      (valores, quantidadeDeFaixas, passo) => {
        const limites = calcularLimitesDasFaixas(valores, quantidadeDeFaixas, passo);
        assert.equal(limites.length, quantidadeDeFaixas - 1);
        assert.ok(limites.slice(1).every((limite, posicao) => limite > limites[posicao]));

        const encontrarFaixa = criarEscalaDeFaixas(limites);
        const faixas = valores.toSorted((a, b) => a - b).map((valor) => encontrarFaixa(valor) ?? -1);
        assert.ok(faixas.every((faixa) => faixa >= 0 && faixa < quantidadeDeFaixas));
        assert.ok(faixas.slice(1).every((faixa, posicao) => faixa >= faixas[posicao]));
      },
    ),
  );
});

test("uma duração escrita em horas e minutos volta ao mesmo número de minutos", () => {
  fc.assert(
    fc.property(fc.double({ min: 0, max: 3_000_000, noNaN: true }), (minutos) => {
      const partes = /^(?:(\d+) h )?(\d{1,2}) min$/.exec(formatarDuracao(minutos));
      assert.ok(partes, formatarDuracao(minutos));
      assert.ok(Number(partes[2]) < 60);
      assert.equal(Number(partes[1] ?? 0) * 60 + Number(partes[2]), Math.round(minutos));
    }),
  );
});

test("uma data nunca muda de dia ao ser escrita em português", () => {
  fc.assert(
    fc.property(fc.date({ min: new Date("1978-01-01"), max: new Date("2100-12-31"), noInvalidDate: true }), (data) => {
      const iso = data.toISOString().slice(0, 10);
      assert.equal(formatarData(iso).split("/").toReversed().join("-"), iso);
    }),
  );
});
