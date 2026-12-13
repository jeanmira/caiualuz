/**
 * Formas dos conjuntos elétricos, já projetadas. O navegador só baixa este
 * arquivo quando a pessoa escolhe a camada "por conjunto elétrico".
 */
import { obterMapaMontado } from "../../mapa/montagem.ts";
import type { FormaDoConjunto } from "../../mapa/tipos.ts";

export function GET(): Response {
  const formas: FormaDoConjunto[] = obterMapaMontado().formasDosConjuntos.map(
    ({ chave, desenho }) => ({ chave, desenho }),
  );
  return new Response(JSON.stringify(formas), {
    headers: { "Content-Type": "application/json; charset=utf-8" },
  });
}
