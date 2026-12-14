/**
 * Números que sobem de zero até o valor final conforme a rolagem. O valor
 * final está no HTML; aqui ele é trocado por zero só quando o movimento é
 * permitido, e devolvido intacto quando o movimento deixa de ser permitido.
 *
 * Enquanto o número conta, o leitor de tela não deve ouvir "0": o elemento
 * animado fica escondido dele (aria-hidden) e uma cópia invisível guarda o
 * valor final. Os componentes que já trazem essa cópia no HTML a reaproveitam.
 */
import { gsap } from "gsap";

import { escreverValorDoContador, type PartesDoNumero, separarNumeroDoTexto } from "./numero_do_contador";

interface ContadorLigado {
  elemento: HTMLElement;
  textoFinal: string;
  copiaCriada: HTMLElement | null;
  tween: gsap.core.Tween | null;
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
      contador.tween?.kill();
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

/**
 * Variante presa à rolagem: o número sobe conforme o elemento atravessa a
 * tela e desconta quando a pessoa rola de volta.
 */
export function ligarContadoresPresosARolagem(elementos: Iterable<HTMLElement>): () => void {
  const contadores: ContadorLigado[] = [];
  for (const { elemento, textoFinal, partes } of listarElementosContaveis(elementos)) {
    const contador: ContadorLigado = {
      elemento,
      textoFinal,
      copiaCriada: criarCopiaParaLeitorDeTela(elemento, textoFinal),
      tween: null,
    };
    const contagem = { valor: 0 };
    contador.tween = gsap.to(contagem, {
      valor: partes.numero,
      ease: "none",
      scrollTrigger: { trigger: elemento, start: "top 92%", end: "top 40%", scrub: 0.6 },
      onUpdate: () => {
        elemento.textContent = escreverValorDoContador(partes, contagem.valor);
      },
    });
    contadores.push(contador);
  }
  return restaurarAoDesligar(contadores);
}
