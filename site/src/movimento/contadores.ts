/**
 * Números que contam de zero até o valor final quando chegam à tela, uma vez
 * só e por tempo. O valor final está no HTML e é o que aparece antes da
 * contagem, depois dela, na impressão e quando o movimento não é permitido.
 *
 * Enquanto o número conta, o leitor de tela não deve ouvir "0": o elemento
 * animado fica escondido dele (aria-hidden) e uma cópia invisível guarda o
 * valor final. Os componentes que já trazem essa cópia no HTML a reaproveitam.
 */
import { gsap } from "gsap";

import { tocarNaEntrada } from "./entrada_unica";
import { escreverValorDoContador, type PartesDoNumero, separarNumeroDoTexto } from "./numero_do_contador";

interface ContadorLigado {
  elemento: HTMLElement;
  textoFinal: string;
  copiaCriada: HTMLElement | null;
  desligar: () => void;
}

interface ElementoContavel {
  elemento: HTMLElement;
  textoFinal: string;
  partes: PartesDoNumero;
}

/** Os elementos que mostram um número que pode contar. */
function listarElementosContaveis(elementos: Iterable<HTMLElement>): ElementoContavel[] {
  const contaveis: ElementoContavel[] = [];
  for (const elemento of elementos) {
    // Elementos com filhos (como <small>) perderiam a marcação ao trocar o texto.
    if (elemento.children.length > 0) continue;
    const textoFinal = elemento.textContent?.trim() ?? "";
    const partes = separarNumeroDoTexto(textoFinal);
    if (partes) contaveis.push({ elemento, textoFinal, partes });
  }
  return contaveis;
}

/** Função que para as contagens e devolve os textos e o HTML originais. */
function restaurarAoDesligar(contadores: ContadorLigado[]): () => void {
  return () => {
    for (const contador of contadores) {
      contador.desligar();
      contador.elemento.textContent = contador.textoFinal;
      if (contador.copiaCriada) {
        contador.copiaCriada.remove();
        contador.elemento.removeAttribute("aria-hidden");
      }
    }
  };
}

function criarCopiaParaLeitorDeTela(elemento: HTMLElement, textoFinal: string): HTMLElement | null {
  if (elemento.getAttribute("aria-hidden") === "true") return null;
  const copia = document.createElement("span");
  copia.className = "visualmente-oculto";
  copia.textContent = textoFinal;
  elemento.setAttribute("aria-hidden", "true");
  elemento.after(copia);
  return copia;
}

const DURACAO_DA_CONTAGEM_EM_SEGUNDOS = 0.8;

/** Liga a contagem de cada número e devolve a função que a desfaz. */
export function ligarContadores(elementos: Iterable<HTMLElement>): () => void {
  const contadores = listarElementosContaveis(elementos).map(({ elemento, textoFinal, partes }): ContadorLigado => ({
    elemento,
    textoFinal,
    copiaCriada: criarCopiaParaLeitorDeTela(elemento, textoFinal),
    desligar: tocarNaEntrada(elemento, () => contarAte(elemento, textoFinal, partes)),
  }));
  return restaurarAoDesligar(contadores);
}

function contarAte(elemento: HTMLElement, textoFinal: string, partes: PartesDoNumero): gsap.core.Tween {
  const contagem = { valor: 0 };
  return gsap.to(contagem, {
    valor: partes.numero,
    duration: DURACAO_DA_CONTAGEM_EM_SEGUNDOS,
    ease: "power2.out",
    onUpdate: () => {
      elemento.textContent = escreverValorDoContador(partes, contagem.valor);
    },
    // O texto do HTML, e não o número recalculado: o fim é sempre o dado exato.
    onComplete: () => {
      elemento.textContent = textoFinal;
    },
  });
}
