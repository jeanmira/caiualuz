import assert from "node:assert/strict";
import test from "node:test";

import { calcularParcelaEmTempoBom } from "../src/dados/percentual_em_tempo_bom.ts";

const resumo = (tempoBom: number, severo: number, semDado: number) => [
  { tipo_de_dia: "tempo_bom" as const, interrupcoes: tempoBom },
  { tipo_de_dia: "clima_severo" as const, interrupcoes: severo },
  { tipo_de_dia: "sem_dado_meteorologico" as const, interrupcoes: semDado },
];

test("a parcela em tempo bom conta só os dias com medição, como na metodologia", () => {
  // Com os dias sem dado no denominador daria 80 / 200 = 40%; o certo é 80 / 100.
  assert.equal(calcularParcelaEmTempoBom(resumo(80, 20, 100)), 0.8);
});

test("sem nenhuma interrupção em dia com medição a parcela não existe", () => {
  assert.equal(calcularParcelaEmTempoBom(resumo(0, 0, 30)), null);
  assert.equal(calcularParcelaEmTempoBom([]), null);
});
