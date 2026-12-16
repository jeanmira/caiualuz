/** Controle deslizante de anos, com um botão que avança o mapa ano a ano. */

// Cada ano fica parado na tela por este tempo, depois de a cor terminar de mudar.
const PAUSA_EM_CADA_ANO_EM_MILISSEGUNDOS = 1200;
// A mesma duração da transição de cor durante a reprodução, em MapaInterativo.astro.
const TROCA_DE_COR_EM_MILISSEGUNDOS = 500;
const INTERVALO_ENTRE_ANOS_EM_MILISSEGUNDOS = PAUSA_EM_CADA_ANO_EM_MILISSEGUNDOS + TROCA_DE_COR_EM_MILISSEGUNDOS;

export interface LinhaDoTempo {
  /** Reflete no controle o ano que o mapa está mostrando. */
  mostrar(posicaoDoAno: number, rotuloDoAno: string): void;
}

export function criarLinhaDoTempo(
  raiz: HTMLElement,
  quantidadeDeAnos: number,
  aoEscolherAno: (posicaoDoAno: number) => void,
): LinhaDoTempo {
  const elementos = buscarElementos(raiz);
  const { controle, botao, anoMostrado } = elementos;
  const reproducao = criarReproducao(elementos, quantidadeDeAnos - 1, aoEscolherAno);

  // Com um ano só não há o que reproduzir.
  botao.disabled = quantidadeDeAnos < 2;
  botao.addEventListener("click", reproducao.alternar);
  pararAoSairDaPagina(reproducao.parar);
  controle.addEventListener("input", () => {
    reproducao.continuarDoAnoEscolhido();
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

interface Reproducao {
  alternar(): void;
  parar(): void;
  /** Para e faz a próxima reprodução partir do ano que a pessoa escolheu. */
  continuarDoAnoEscolhido(): void;
}

/** Avança um ano por vez, com uma pausa em cada um, do primeiro ao último. */
function criarReproducao(
  { controle, textoDoBotao, mapa }: ElementosDaLinhaDoTempo,
  ultimaPosicao: number,
  aoEscolherAno: (posicaoDoAno: number) => void,
): Reproducao {
  let temporizador: number | undefined;
  // O mapa abre no último ano completo, quase no fim da linha. Sem uma pausa ou um
  // ano escolhido pela pessoa, a reprodução começa do primeiro.
  let continuarDoAnoMostrado = false;

  function parar(): void {
    window.clearTimeout(temporizador);
    temporizador = undefined;
    delete mapa.dataset.reproduzindo;
    // O texto do botão já diz o que ele faz; "aria-pressed" junto seria anunciado em dobro.
    textoDoBotao.textContent = "Reproduzir";
  }

  function avancar(): void {
    const proximaPosicao = Number(controle.value) + 1;
    aoEscolherAno(proximaPosicao);
    continuarDoAnoMostrado = proximaPosicao < ultimaPosicao;
    // Depois do último ano, só termina quando a cor acaba de mudar.
    temporizador = continuarDoAnoMostrado
      ? window.setTimeout(avancar, INTERVALO_ENTRE_ANOS_EM_MILISSEGUNDOS)
      : window.setTimeout(parar, TROCA_DE_COR_EM_MILISSEGUNDOS);
  }

  function reproduzir(): void {
    mapa.dataset.reproduzindo = "";
    if (!continuarDoAnoMostrado || Number(controle.value) >= ultimaPosicao) aoEscolherAno(0);
    continuarDoAnoMostrado = true;
    textoDoBotao.textContent = "Pausar";
    temporizador = window.setTimeout(avancar, INTERVALO_ENTRE_ANOS_EM_MILISSEGUNDOS);
  }

  return {
    parar,
    alternar: () => (temporizador === undefined ? reproduzir() : parar()),
    continuarDoAnoEscolhido() {
      parar();
      continuarDoAnoMostrado = true;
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

interface ElementosDaLinhaDoTempo {
  controle: HTMLInputElement;
  botao: HTMLButtonElement;
  textoDoBotao: HTMLElement;
  anoMostrado: HTMLElement;
  /** O mapa inteiro: é nele que o CSS muda o ritmo da troca de cor. */
  mapa: HTMLElement;
}

function buscarElementos(raiz: HTMLElement): ElementosDaLinhaDoTempo {
  const controle = raiz.querySelector<HTMLInputElement>("[data-ano]");
  const botao = raiz.querySelector<HTMLButtonElement>("[data-reproduzir]");
  const textoDoBotao = raiz.querySelector<HTMLElement>("[data-texto-do-botao]");
  const anoMostrado = raiz.querySelector<HTMLElement>("[data-ano-mostrado]");
  if (!controle || !botao || !textoDoBotao || !anoMostrado) {
    throw new Error("A linha do tempo do mapa está incompleta no HTML.");
  }
  return { controle, botao, textoDoBotao, anoMostrado, mapa: raiz.closest<HTMLElement>("[data-mapa]") ?? raiz };
}
