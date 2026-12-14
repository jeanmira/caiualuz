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
  const { controle, botao, textoDoBotao, anoMostrado } = buscarElementos(raiz);
  const ultimaPosicao = quantidadeDeAnos - 1;
  let temporizador: number | undefined;

  function parar(): void {
    window.clearInterval(temporizador);
    temporizador = undefined;
    // O texto do botão já diz o que ele faz; "aria-pressed" junto seria anunciado em dobro.
    textoDoBotao.textContent = "Reproduzir";
  }

  function avancar(): void {
    const proximaPosicao = Number(controle.value) + 1;
    aoEscolherAno(proximaPosicao);
    if (proximaPosicao >= ultimaPosicao) parar();
  }

  function reproduzir(): void {
    // Se já está no último ano, a reprodução recomeça do primeiro.
    if (Number(controle.value) >= ultimaPosicao) aoEscolherAno(0);
    textoDoBotao.textContent = "Pausar";
    temporizador = window.setInterval(avancar, INTERVALO_ENTRE_ANOS_EM_MILISSEGUNDOS);
  }

  // Com um ano só não há o que reproduzir.
  botao.disabled = ultimaPosicao < 1;
  botao.addEventListener("click", () => (temporizador === undefined ? reproduzir() : parar()));
  pararAoSairDaPagina(parar);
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

/** A reprodução não continua com a aba escondida nem depois de sair da página. */
function pararAoSairDaPagina(parar: () => void): void {
  document.addEventListener("visibilitychange", () => {
    if (document.hidden) parar();
  });
  window.addEventListener("pagehide", parar);
}

function buscarElementos(raiz: HTMLElement) {
  const controle = raiz.querySelector<HTMLInputElement>("[data-ano]");
  const botao = raiz.querySelector<HTMLButtonElement>("[data-reproduzir]");
  const textoDoBotao = raiz.querySelector<HTMLElement>("[data-texto-do-botao]");
  const anoMostrado = raiz.querySelector<HTMLElement>("[data-ano-mostrado]");
  if (!controle || !botao || !textoDoBotao || !anoMostrado) {
    throw new Error("A linha do tempo do mapa está incompleta no HTML.");
  }
  return { controle, botao, textoDoBotao, anoMostrado };
}
