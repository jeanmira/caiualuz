/**
 * Movimento leve das páginas de município e de ranking: o título sobe
 * palavra por palavra, os números em destaque contam até o valor, as colunas
 * dos gráficos crescem da base e as linhas de referência se desenham. Com
 * movimento reduzido, nada disso roda e a página aparece pronta.
 */
import { gsap } from "gsap";
import { DrawSVGPlugin } from "gsap/DrawSVGPlugin";
import { ScrollTrigger } from "gsap/ScrollTrigger";
import { SplitText } from "gsap/SplitText";

import { ligarContadores } from "./contadores";
import { CONDICOES_DE_MOVIMENTO } from "./ritmo";

gsap.registerPlugin(ScrollTrigger, SplitText, DrawSVGPlugin);

function animarTituloPrincipal(): void {
  const titulo = document.querySelector<HTMLElement>("main h1");
  if (!titulo) return;
  const divisao = SplitText.create(titulo, { type: "words", aria: "auto" });
  gsap.from(divisao.words, { opacity: 0, yPercent: 40, duration: 0.6, stagger: 0.05, ease: "power3.out" });
}

function animarGraficos(): void {
  for (const figura of document.querySelectorAll<HTMLElement>("main figure")) {
    const colunas = figura.querySelectorAll(".coluna");
    const referencias = figura.querySelectorAll(".referencia");
    const valores = figura.querySelectorAll(".valor-da-coluna");
    const barras = figura.querySelectorAll(".barras .barra");
    if (colunas.length + barras.length === 0) continue;
    const linhaDoTempo = gsap.timeline({ scrollTrigger: { trigger: figura, start: "top 80%", once: true } });
    if (colunas.length > 0) {
      linhaDoTempo.from(colunas, {
        scaleY: 0,
        transformOrigin: "50% 100%",
        duration: 0.55,
        stagger: 0.04,
        ease: "power2.out",
      });
    }
    if (barras.length > 0) {
      linhaDoTempo.from(barras, { scaleX: 0, transformOrigin: "0% 50%", duration: 0.55, stagger: 0.02, ease: "power2.out" });
    }
    if (referencias.length > 0) {
      linhaDoTempo.from(referencias, { drawSVG: "0%", duration: 0.3, stagger: 0.03 }, "-=0.3");
    }
    if (valores.length > 0) linhaDoTempo.from(valores, { opacity: 0, duration: 0.25, stagger: 0.03 }, "-=0.2");
  }
}

/** No ranking, cada medidor enche da esquerda quando a linha chega à tela. */
function animarMedidoresDoRanking(): void {
  const medidores = document.querySelectorAll(".ranking .preenchimento");
  if (medidores.length === 0) return;
  gsap.set(medidores, { scaleX: 0, transformOrigin: "0% 50%" });
  ScrollTrigger.batch(medidores, {
    start: "top 95%",
    once: true,
    onEnter: (lote) => gsap.to(lote, { scaleX: 1, duration: 0.6, stagger: 0.05, ease: "power2.out" }),
  });
}

gsap.matchMedia().add(CONDICOES_DE_MOVIMENTO, (contexto) => {
  if (!contexto.conditions?.movimentoPermitido) return undefined;
  animarTituloPrincipal();
  animarGraficos();
  animarMedidoresDoRanking();
  return ligarContadores(
    document.querySelectorAll<HTMLElement>(".indicadores-em-destaque .valor, [data-contador]"),
  );
});
