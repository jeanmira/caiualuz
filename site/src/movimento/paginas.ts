/**
 * Movimento das páginas de município e de ranking: o título sobe palavra por
 * palavra; os números em destaque, as colunas dos gráficos e as linhas de
 * referência acompanham a rolagem nos dois sentidos (scrub): rolando para
 * cima, eles se desfazem. Com movimento reduzido, nada disso roda e a página
 * aparece pronta. Os medidores do ranking enchem pelo CSS (ranking.astro).
 */
import { gsap } from "gsap";
import { DrawSVGPlugin } from "gsap/DrawSVGPlugin";
import { ScrollTrigger } from "gsap/ScrollTrigger";
import { SplitText } from "gsap/SplitText";

import { ligarContadoresPresosARolagem } from "./contadores";
import { animarGraficos } from "./graficos";
import { CONDICOES_DE_MOVIMENTO } from "./ritmo";

gsap.registerPlugin(ScrollTrigger, SplitText, DrawSVGPlugin);

function animarTituloPrincipal(): void {
  const titulo = document.querySelector<HTMLElement>("main h1");
  if (!titulo) return;
  const divisao = SplitText.create(titulo, { type: "words", aria: "auto" });
  gsap.from(divisao.words, { opacity: 0, yPercent: 40, duration: 0.6, stagger: 0.05, ease: "power3.out" });
}

gsap.matchMedia().add(CONDICOES_DE_MOVIMENTO, (contexto) => {
  if (!contexto.conditions?.movimentoPermitido) return undefined;
  animarTituloPrincipal();
  animarGraficos(document.querySelectorAll<HTMLElement>("main figure"));
  return ligarContadoresPresosARolagem(
    document.querySelectorAll<HTMLElement>(".indicadores-em-destaque .valor, [data-contador]"),
  );
});
