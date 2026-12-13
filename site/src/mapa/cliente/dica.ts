/** Dica com o nome e o valor, mostrada ao passar o mouse ou ao focar uma forma pelo teclado. */

const DISTANCIA_DO_PONTEIRO_EM_PIXELS = 14;

export interface Dica {
  mostrar(nome: string, valor: string, posicaoNaTela: { x: number; y: number }): void;
  esconder(): void;
}

export function criarDica(elemento: HTMLElement, palco: HTMLElement): Dica {
  const campoDoNome = elemento.querySelector<HTMLElement>("[data-nome]");
  const campoDoValor = elemento.querySelector<HTMLElement>("[data-valor]");
  return {
    mostrar(nome, valor, posicaoNaTela) {
      if (campoDoNome) campoDoNome.textContent = nome;
      if (campoDoValor) campoDoValor.textContent = valor;
      elemento.hidden = false;
      const limites = palco.getBoundingClientRect();
      // A dica fica à direita e abaixo do ponteiro, mas nunca sai do mapa.
      const esquerda = Math.min(
        posicaoNaTela.x - limites.left + DISTANCIA_DO_PONTEIRO_EM_PIXELS,
        limites.width - elemento.offsetWidth,
      );
      const topo = Math.min(
        posicaoNaTela.y - limites.top + DISTANCIA_DO_PONTEIRO_EM_PIXELS,
        limites.height - elemento.offsetHeight,
      );
      elemento.style.left = `${Math.max(0, esquerda)}px`;
      elemento.style.top = `${Math.max(0, topo)}px`;
    },
    esconder() {
      elemento.hidden = true;
    },
  };
}
