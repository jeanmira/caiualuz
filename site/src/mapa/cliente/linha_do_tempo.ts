/** Controle deslizante de anos, com um botão que avança o mapa ano a ano. */

const INTERVALO_ENTRE_ANOS_EM_MILISSEGUNDOS = 1100;

export interface LinhaDoTempo {
  /** Reflete no controle o ano que o mapa está mostrando. */
  mostrar(posicaoDoAno: number, rotuloDoAno: string): void;
}

export function criarLinhaDoTempo(
  raiz: HTMLElement,
  quantidadeDeAnos: number,
  aoEscolherAno: (posicaoDoAno: number) => void,
): LinhaDoTempo {
  const controle = raiz.querySelector<HTMLInputElement>("[data-ano]");
  const botao = raiz.querySelector<HTMLButtonElement>("[data-reproduzir]");
  const textoDoBotao = raiz.querySelector<HTMLElement>("[data-texto-do-botao]");
  const anoMostrado = raiz.querySelector<HTMLElement>("[data-ano-mostrado]");
  if (!controle || !botao || !textoDoBotao || !anoMostrado) {
    throw new Error("A linha do tempo do mapa está incompleta no HTML.");
  }
  const ultimaPosicao = quantidadeDeAnos - 1;
  let temporizador: number | undefined;

  function parar(): void {
    window.clearInterval(temporizador);
    temporizador = undefined;
    botao?.setAttribute("aria-pressed", "false");
    if (textoDoBotao) textoDoBotao.textContent = "Reproduzir";
  }

  function avancar(): void {
    const proximaPosicao = Number(controle?.value) + 1;
    aoEscolherAno(proximaPosicao);
    if (proximaPosicao >= ultimaPosicao) parar();
  }

  function reproduzir(): void {
    // Se já está no último ano, a reprodução recomeça do primeiro.
    if (Number(controle?.value) >= ultimaPosicao) aoEscolherAno(0);
    botao?.setAttribute("aria-pressed", "true");
    if (textoDoBotao) textoDoBotao.textContent = "Pausar";
    temporizador = window.setInterval(avancar, INTERVALO_ENTRE_ANOS_EM_MILISSEGUNDOS);
  }

  botao.addEventListener("click", () => (temporizador === undefined ? reproduzir() : parar()));
  controle.addEventListener("input", () => {
    parar();
    aoEscolherAno(Number(controle.value));
  });

  return {
    mostrar(posicaoDoAno, rotuloDoAno) {
      controle.value = String(posicaoDoAno);
      controle.setAttribute("aria-valuetext", rotuloDoAno);
      anoMostrado.textContent = rotuloDoAno;
    },
  };
}
