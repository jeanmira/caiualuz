/**
 * Ponto de entrada do movimento da página inicial. O gsap.matchMedia() separa
 * quem aceita movimento de quem pediu movimento reduzido: no segundo caso,
 * nada se move, e o mapa da história troca de estado direto, sem transição.
 * Se a preferência mudar com a página aberta, tudo é desfeito e refeito.
 */
import { gsap } from "gsap";
import { DrawSVGPlugin } from "gsap/DrawSVGPlugin";
import { ScrollTrigger } from "gsap/ScrollTrigger";
import { SplitText } from "gsap/SplitText";

import { ligarContadores } from "../../movimento/contadores";
import { CONDICOES_DE_MOVIMENTO, criarRitmo } from "../../movimento/ritmo";
import { acenderAbertura } from "./abertura";
import { revelarMapaLivre, revelarTitulos } from "./entradas";
import { desenharGraficoDoClima } from "./grafico_do_clima";
import { ligarMapaDaHistoria } from "./mapa_da_historia";

gsap.registerPlugin(ScrollTrigger, SplitText, DrawSVGPlugin);

function encontrar<Elemento extends Element>(seletor: string): Elemento | null {
  return document.querySelector<Elemento>(seletor);
}

gsap.matchMedia().add(CONDICOES_DE_MOVIMENTO, (contexto) => {
  const movimentoPermitido = Boolean(contexto.conditions?.movimentoPermitido);
  const ritmo = criarRitmo(movimentoPermitido);

  const historia = encontrar<HTMLElement>("[data-historia]");
  const desfazerMapaDaHistoria = historia ? ligarMapaDaHistoria(historia, ritmo) : () => {};
  if (!movimentoPermitido) return desfazerMapaDaHistoria;

  const abertura = encontrar<HTMLElement>("[data-abertura]");
  if (abertura) acenderAbertura(abertura);
  const restaurarContadores = ligarContadores(document.querySelectorAll<HTMLElement>("[data-contador]"));
  const graficoDoClima = encontrar<HTMLElement>("[data-grafico-do-clima]");
  if (graficoDoClima) desenharGraficoDoClima(graficoDoClima);
  revelarTitulos(document.querySelectorAll<HTMLElement>(".clima-da-historia h2, .explore h2, .numeros-do-estado h2"));
  const explore = encontrar<HTMLElement>("[data-explore]");
  if (explore) revelarMapaLivre(explore);
  return () => {
    restaurarContadores();
    desfazerMapaDaHistoria();
  };
});
