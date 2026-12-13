/** Dados compactos do mapa, baixados pelo navegador para trocar de indicador e de ano. */
import { obterMapaMontado } from "../../mapa/montagem.ts";

export function GET(): Response {
  return new Response(JSON.stringify(obterMapaMontado().dados), {
    headers: { "Content-Type": "application/json; charset=utf-8" },
  });
}
