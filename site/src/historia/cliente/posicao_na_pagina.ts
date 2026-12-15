/**
 * Guarda em que ponto da página inicial a pessoa estava e volta a ele.
 *
 * Os passos do município só entram na página depois que os dados chegam, e a
 * página cresce. Ao recarregar ou voltar, o navegador restaura a rolagem antes
 * disso e deixaria a pessoa em outra parte. Por isso a posição é guardada em
 * relação ao passo ou à seção em que ela estava, no histórico do navegador.
 */
const ESPERA_PELO_FIM_DA_ROLAGEM_EM_MILISSEGUNDOS = 150;
const ANCORAS = "[data-passo], [data-escolha], [data-explore], .clima-do-estado-na-inicial, .numeros-do-estado";

interface PosicaoGuardada {
  ancora: number;
  deslocamento: number;
}

function listarAncoras(): HTMLElement[] {
  return [...document.querySelectorAll<HTMLElement>(ANCORAS)];
}

/**
 * Com um município escolhido, guarda a última âncora que já passou do meio da
 * tela sempre que a rolagem para. Sem município a página não cresce, e a
 * restauração do próprio navegador basta.
 */
export function guardarPosicaoAoRolar(haMunicipioEscolhido: () => boolean): void {
  let espera: number | undefined;
  window.addEventListener(
    "scroll",
    () => {
      window.clearTimeout(espera);
      espera = window.setTimeout(() => {
        if (haMunicipioEscolhido()) guardarPosicao();
      }, ESPERA_PELO_FIM_DA_ROLAGEM_EM_MILISSEGUNDOS);
    },
    { passive: true },
  );
}

function guardarPosicao(): void {
  const meioDaTela = window.innerHeight / 2;
  const ancoras = listarAncoras();
  const ancora = ancoras.findLastIndex((elemento) => !elemento.hidden && elemento.getBoundingClientRect().top <= meioDaTela);
  if (ancora < 0) return;
  const posicao: PosicaoGuardada = { ancora, deslocamento: ancoras[ancora].getBoundingClientRect().top };
  window.history.replaceState({ ...window.history.state, posicao }, "");
  // A restauração do navegador viria antes de a página crescer, no lugar errado.
  window.history.scrollRestoration = "manual";
}

/** Volta ao ponto guardado, se houver; chamado quando a página já tem o tamanho final. */
export function voltarAPosicaoGuardada(): void {
  const posicao = (window.history.state as { posicao?: PosicaoGuardada } | null)?.posicao;
  const ancora = posicao && listarAncoras()[posicao.ancora];
  if (!ancora || ancora.hidden) return;
  window.scrollTo({ top: window.scrollY + ancora.getBoundingClientRect().top - posicao.deslocamento, behavior: "instant" });
}
