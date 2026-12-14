/**
 * O nome do site acende letra por letra, com a oscilação de uma lâmpada que
 * firma. Só a opacidade das letras muda; o brilho é fixo, no CSS.
 */
import { gsap } from "gsap";
import { SplitText } from "gsap/SplitText";

// Cada letra pisca três vezes antes de ficar acesa.
const INTERVALO_ENTRE_LETRAS = 0.085;
const PISCADAS_DE_CADA_LETRA = [
  { opacidade: 1, duracao: 0.04 },
  { opacidade: 0.25, duracao: 0.06 },
  { opacidade: 1, duracao: 0.07 },
];

export function acenderAbertura(raiz: HTMLElement): void {
  const titulo = raiz.querySelector<HTMLElement>("[data-titulo-que-acende]");
  if (!titulo) return;
  // O SplitText põe o texto inteiro em aria-label e esconde as letras soltas
  // do leitor de tela, que continua lendo a palavra normalmente.
  const divisao = SplitText.create(titulo, { type: "chars", aria: "auto" });
  // As letras apagam na hora; a timeline com atraso só cuida de acendê-las.
  gsap.set(divisao.chars, { opacity: 0.06 });
  const linhaDoTempo = gsap.timeline({ delay: 0.25 });
  divisao.chars.forEach((letra, posicao) => {
    let momento = posicao * INTERVALO_ENTRE_LETRAS;
    for (const piscada of PISCADAS_DE_CADA_LETRA) {
      linhaDoTempo.to(letra, { opacity: piscada.opacidade, duration: piscada.duracao, ease: "none" }, momento);
      momento += piscada.duracao;
    }
  });
  // A palavra inteira oscila de leve e estabiliza, como a lâmpada que firma.
  linhaDoTempo.to(titulo, { opacity: 0.78, duration: 0.06, repeat: 3, yoyo: true, ease: "none" }, ">0.15");
  linhaDoTempo.from(
    raiz.querySelectorAll(".subtitulo-da-abertura, [data-convite-para-rolar]"),
    { opacity: 0, y: 14, duration: 0.6, stagger: 0.15, ease: "power2.out" },
    ">-0.1",
  );
}
