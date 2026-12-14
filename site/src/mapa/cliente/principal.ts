/**
 * Liga a interação do mapa por cima do SVG que já veio pronto no HTML.
 *
 * Sem este arquivo a página continua funcionando: o mapa aparece pintado e
 * cada município é um link para a sua página.
 */
import type { DadosDoMapa } from "../tipos.ts";
import { atualizar, mudarEstado, prepararBusca, voltarAoEstadoInteiro } from "./acoes_do_mapa.ts";
import { criarAvisoDeZoom } from "./aviso_de_zoom.ts";
import { criarCamera } from "./camera.ts";
import { buscarElementosDoMapa, type ContextoDoMapa, type ElementosDoMapa, indexarPorChave, type PecasDoMapa } from "./contexto_do_mapa.ts";
import { criarDica } from "./dica.ts";
import { ligarEventosDoMapa } from "./eventos_do_mapa.ts";
import { criarLinhaDoTempo } from "./linha_do_tempo.ts";
import { criarPainel } from "./painel.ts";

const DURACAO_DAS_TRANSICOES_EM_MILISSEGUNDOS = 300;

async function baixarDados(endereco: string): Promise<DadosDoMapa> {
  const resposta = await fetch(endereco);
  if (!resposta.ok) throw new Error(`Falha ao baixar ${endereco}: ${resposta.status}`);
  return (await resposta.json()) as DadosDoMapa;
}

/** Cria câmera, dica, painel e linha do tempo; as peças chamam de volta as ações pelo contexto. */
function criarPecas(elementos: ElementosDoMapa, dados: DadosDoMapa, duracao: number, contexto: () => ContextoDoMapa): PecasDoMapa {
  const avisoDeZoom = criarAvisoDeZoom(elementos.avisoDeZoom);
  return {
    camera: criarCamera(
      elementos.svg,
      elementos.grupoDaCamera,
      duracao,
      (ampliado) => {
        elementos.svg.classList.toggle("ampliado", ampliado);
        elementos.botaoDeVoltar.hidden = !ampliado && contexto().estado.chaveSelecionada === null;
      },
      avisoDeZoom.mostrar,
    ),
    dica: criarDica(elementos.dica, elementos.palco),
    painel: criarPainel(elementos.painel, duracao, () => voltarAoEstadoInteiro(contexto())),
    linhaDoTempo: criarLinhaDoTempo(elementos.linhaDoTempo, dados.anos.length, (posicaoDoAno) =>
      mudarEstado(contexto(), { posicaoDoAno }),
    ),
  };
}

function ligarMapa(raiz: HTMLElement, dados: DadosDoMapa): void {
  const elementos = buscarElementosDoMapa(raiz);
  const semAnimacao = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const duracao = semAnimacao ? 0 : DURACAO_DAS_TRANSICOES_EM_MILISSEGUNDOS;
  // As peças precisam do contexto e o contexto precisa das peças: a função
  // devolve o contexto quando ele já existe.
  let contexto: ContextoDoMapa | undefined;
  const lerContexto = () => contexto as ContextoDoMapa;
  contexto = {
    elementos,
    dados,
    itemPorChaveDeCadaCamada: {
      municipios: indexarPorChave(dados.camadas.municipios.itens),
      conjuntos: indexarPorChave(dados.camadas.conjuntos.itens),
    },
    duracao,
    estado: { camada: "municipios", posicaoDoIndicador: 0, posicaoDoAno: dados.posicaoDoAnoInicial, chaveSelecionada: null },
    pecas: criarPecas(elementos, dados, duracao, lerContexto),
    camadaPedida: "municipios",
    formaEmDestaque: null,
    formaQueAbriuOPainel: null,
  };
  ligarEventosDoMapa(contexto);
  prepararBusca(contexto);
  atualizar(contexto);
  raiz.dataset.pronto = "";
}

const raizDoMapa = document.querySelector<HTMLElement>("[data-mapa]");
if (raizDoMapa) {
  baixarDados(raizDoMapa.dataset.enderecoDosDados ?? "")
    .then((dados) => ligarMapa(raizDoMapa, dados))
    .catch((erro: unknown) => {
      // O mapa continua utilizável como veio no HTML; o erro fica registrado para diagnóstico.
      console.error("Não foi possível ligar a interação do mapa.", erro);
      raizDoMapa.dataset.semInteracao = "";
    });
}
