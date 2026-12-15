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

import { ligarContadores } from "../../movimento/contadores";
import { animarGraficos } from "../../movimento/graficos";
import { ligarComPreferenciaDeMovimento } from "../../movimento/preferencia_de_movimento";
import { acenderAbertura } from "./abertura";
import { revelarMapaLivre, revelarTitulos } from "./entradas";
import { comportamentoDaRolagem, guardarEnvioAntecipado, ligarEscolhaDoMunicipio } from "./escolha_do_municipio";
import { desenharGraficoDoClima } from "./grafico_do_clima";
import { ligarInteracaoDaHistoria } from "./interacao_da_historia";
import { ligarMapaDaHistoria } from "./mapa_da_historia";
import { guardarPosicaoAoRolar, voltarAPosicaoGuardada } from "./posicao_na_pagina";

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
  const desligarContadores = ligarContadores(document.querySelectorAll<HTMLElement>("[data-contador]"));
  const graficoDoClima = encontrar<HTMLElement>("[data-grafico-do-clima]");
  const desligarGraficoDoClima = graficoDoClima ? desenharGraficoDoClima(graficoDoClima) : () => {};
  revelarTitulos(document.querySelectorAll<HTMLElement>(".clima-do-estado-na-inicial h2, .explore h2, .numeros-do-estado h2"));
  const desligarGraficos = animarGraficos(document.querySelectorAll<HTMLElement>(".numeros-do-estado figure"));
  const explore = encontrar<HTMLElement>("[data-explore]");
  if (explore) revelarMapaLivre(explore);
  return () => {
    desligarContadores();
    desligarGraficoDoClima();
    desligarGraficos();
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

const formularioDaEscolha = encontrar<HTMLFormElement>("[data-formulario-da-escolha]");
const refazerEnvioAntecipado = guardarEnvioAntecipado(formularioDaEscolha);

// Duas tarefas separadas: nenhuma vira uma tarefa longa que trava a página.
quandoOcioso(() => {
  const movimento = ligarComPreferenciaDeMovimento(montarCoreografia, encontrar<HTMLElement>("[data-aviso-de-movimento]"));
  quandoOcioso(() => {
    if (!historia) return;
    ligarInteracaoDaHistoria(historia, anosDaHistoria);
    guardarPosicaoAoRolar(() => chaveEscolhida !== null);
    ligarEscolhaDoMunicipio({
      raizDaHistoria: historia,
      formulario: formularioDaEscolha,
      aoMudar: (chave, rolarAteOMunicipio) => {
        chaveEscolhida = chave;
        movimento.remontar();
        if (rolarAteOMunicipio) mostrarMunicipioEscolhido();
        else voltarAPosicaoGuardada();
      },
    });
    refazerEnvioAntecipado();
  });
});

/** Rola até o começo da história do município e leva o foco, para o leitor de tela acompanhar. */
function mostrarMunicipioEscolhido(): void {
  encontrar<HTMLElement>('[data-passo="municipio-zoom"]')?.scrollIntoView({ behavior: comportamentoDaRolagem() });
  encontrar<HTMLElement>("[data-nome-do-escolhido]")?.focus({ preventScroll: true });
}
