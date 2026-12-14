/**
 * Ponto de entrada do movimento da página inicial.
 *
 * A coreografia inteira (história do estado, história do município escolhido,
 * contadores e gráficos) é montada de uma vez e remontada quando a preferência
 * de movimento muda ou quando a pessoa escolhe outro município. A abertura e a
 * interação com o mapa da história ficam fora dela: não dependem da rolagem.
 */
import { gsap } from "gsap";
import { DrawSVGPlugin } from "gsap/DrawSVGPlugin";
import { ScrollTrigger } from "gsap/ScrollTrigger";
import { SplitText } from "gsap/SplitText";

import { ligarContadoresPresosARolagem } from "../../movimento/contadores";
import { animarGraficos } from "../../movimento/graficos";
import { type ControleDoMovimento, ligarComPreferenciaDeMovimento } from "../../movimento/preferencia_de_movimento";
import { acenderAbertura } from "./abertura";
import { revelarMapaLivre, revelarTitulos } from "./entradas";
import { ligarEscolhaDoMunicipio } from "./escolha_do_municipio";
import { desenharGraficoDoClima } from "./grafico_do_clima";
import { ligarInteracaoDaHistoria } from "./interacao_da_historia";
import { ligarMapaDaHistoria } from "./mapa_da_historia";

gsap.registerPlugin(ScrollTrigger, SplitText, DrawSVGPlugin);

function encontrar<Elemento extends Element>(seletor: string): Elemento | null {
  return document.querySelector<Elemento>(seletor);
}

const historia = encontrar<HTMLElement>("[data-historia]");
const anosDaHistoria = (encontrar<SVGSVGElement>("[data-desenho-da-historia]")?.dataset.anos ?? "").split(" ");
let chaveEscolhida: string | null = null;

function montarCoreografia(movimentoPermitido: boolean): () => void {
  const desfazerMapa = historia ? ligarMapaDaHistoria(historia, movimentoPermitido, chaveEscolhida) : () => {};
  if (!movimentoPermitido) return desfazerMapa;
  const restaurarContadores = ligarContadoresPresosARolagem(document.querySelectorAll<HTMLElement>("[data-contador]"));
  const graficoDoClima = encontrar<HTMLElement>("[data-grafico-do-clima]");
  if (graficoDoClima) desenharGraficoDoClima(graficoDoClima);
  revelarTitulos(document.querySelectorAll<HTMLElement>(".clima-do-estado-na-inicial h2, .explore h2, .numeros-do-estado h2"));
  animarGraficos(document.querySelectorAll<HTMLElement>(".numeros-do-estado figure"));
  const explore = encontrar<HTMLElement>("[data-explore]");
  if (explore) revelarMapaLivre(explore);
  return () => {
    restaurarContadores();
    desfazerMapa();
  };
}

const abertura = encontrar<HTMLElement>("[data-abertura]");
const pedeMenosMovimento = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
if (abertura && !pedeMenosMovimento) acenderAbertura(abertura);

/**
 * A abertura é a única coisa na primeira tela; o resto da coreografia fica
 * abaixo dela. Montá-lo no primeiro momento ocioso do navegador deixa a
 * página responder mais cedo.
 */
function quandoOcioso(tarefa: () => void): void {
  if ("requestIdleCallback" in window) window.requestIdleCallback(tarefa, { timeout: 600 });
  else setTimeout(tarefa, 1);
}

// Duas tarefas separadas: nenhuma vira uma tarefa longa que trava a página.
quandoOcioso(() => {
  const movimento = ligarComPreferenciaDeMovimento(montarCoreografia, encontrar<HTMLElement>("[data-aviso-de-movimento]"));
  quandoOcioso(() => {
    ligarEscolhaEInteracao(movimento).catch((erro: unknown) => {
      console.error("Não foi possível ligar a escolha do município.", erro);
    });
  });
});

async function ligarEscolhaEInteracao(movimento: ControleDoMovimento): Promise<void> {
  if (!historia) return;
  ligarInteracaoDaHistoria(historia, anosDaHistoria);
  const escolha = await ligarEscolhaDoMunicipio({
    raizDaHistoria: historia,
    formulario: encontrar<HTMLFormElement>("[data-formulario-da-escolha]"),
    aoMudar: (rolarAteOMunicipio) => {
      chaveEscolhida = escolha.chaveEscolhida();
      movimento.remontar();
      if (rolarAteOMunicipio) {
        encontrar<HTMLElement>('[data-passo="municipio-zoom"]')?.scrollIntoView({ behavior: pedeMenosMovimento ? "auto" : "smooth" });
      }
    },
  });
}
