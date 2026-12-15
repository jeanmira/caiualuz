/**
 * Escolha do município na página inicial: pela busca grande, por um clique no
 * mapa da história ou pelo endereço da página (?municipio=toledo). A escolha
 * vai para o endereço, para poder ser compartilhada, e acompanha os botões
 * voltar e avançar do navegador.
 */
import { descreverBuscaSemEscolha, listarPorNome } from "../../mapa/busca";
import { obterDadosDoMapa } from "../../mapa/dados_no_navegador";
import { EVENTO_DE_ESCOLHER_MUNICIPIO, type PedidoDeEscolha } from "../../mapa/eventos";
import type { HistoriaDoMunicipio } from "../municipio_da_historia";
import { extrairNomeDoEndereco } from "./interacao_da_historia";
import { preencherPassosDoMunicipio } from "./passos_do_municipio";

const PARAMETRO_DO_ENDERECO = "municipio";

interface OpcoesDaEscolha {
  raizDaHistoria: HTMLElement;
  formulario: HTMLFormElement | null;
  /** Chamado depois que a escolha muda e os passos já foram mostrados ou escondidos. */
  aoMudar: (chave: string | null, rolarAteOMunicipio: boolean) => void;
}

interface MunicipioParaEscolha {
  chave: string;
  nome: string;
  endereco: string;
}

interface ModoDaEscolha {
  /** Grava a escolha no endereço da página, como uma entrada nova do histórico. */
  guardarNoEndereco: boolean;
  rolar: boolean;
}

const AVISO_SEM_DADOS =
  "Não foi possível carregar os municípios. Confira a conexão e tente de novo, ou use a lista de municípios abaixo.";

/** Com menos movimento pedido no sistema, a página salta em vez de deslizar. */
export function comportamentoDaRolagem(): ScrollBehavior {
  return window.matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth";
}

/**
 * A busca só é ligada quando o navegador fica ocioso. Até lá, quem apertar
 * Enter não perde o pedido: ele fica guardado e é refeito pela função devolvida.
 */
export function guardarEnvioAntecipado(formulario: HTMLFormElement | null): () => void {
  let houveEnvio = false;
  const guardar = (evento: Event) => {
    evento.preventDefault();
    houveEnvio = true;
  };
  formulario?.addEventListener("submit", guardar);
  return () => {
    formulario?.removeEventListener("submit", guardar);
    if (houveEnvio) formulario?.requestSubmit();
  };
}

/** Liga a busca, o mapa, o endereço e o histórico do navegador à escolha do município. */
export function ligarEscolhaDoMunicipio(opcoes: OpcoesDaEscolha): void {
  const { raizDaHistoria, formulario, aoMudar } = opcoes;
  // Cada pedido tem um número: a resposta de um pedido antigo é descartada, para
  // não trocar uma escolha mais nova.
  let ultimoPedido = 0;

  async function escolher(endereco: string | null, { guardarNoEndereco, rolar }: ModoDaEscolha): Promise<void> {
    ultimoPedido += 1;
    const pedido = ultimoPedido;
    const historia = endereco === null ? null : await baixarHistoria(raizDaHistoria, endereco);
    if (pedido !== ultimoPedido) return;
    mostrarHistoria(raizDaHistoria, historia);
    if (guardarNoEndereco) atualizarEndereco(historia && endereco);
    // O aviso muda a altura da página: vem antes de aoMudar, que mede as posições.
    avisar(descreverResultado(endereco, historia));
    aoMudar(historia?.chave ?? null, rolar && historia !== null);
  }

  function escolherComAviso(endereco: string | null, modo: ModoDaEscolha): void {
    const pedido = ultimoPedido + 1;
    escolher(endereco, modo).catch((erro: unknown) => {
      console.error("Não foi possível mostrar a história do município.", erro);
      if (pedido !== ultimoPedido) return;
      avisar(AVISO_SEM_DADOS);
      if (modo.guardarNoEndereco) return;
      // O endereço já é de outro município: a história anterior não pode continuar na tela.
      mostrarHistoria(raizDaHistoria, null);
      aoMudar(null, false);
    });
  }

  ligarFormulario(formulario, (endereco) => escolherComAviso(endereco, { guardarNoEndereco: true, rolar: true }));
  document.addEventListener(EVENTO_DE_ESCOLHER_MUNICIPIO, (evento) => {
    const { endereco } = (evento as CustomEvent<PedidoDeEscolha>).detail;
    escolherComAviso(endereco, { guardarNoEndereco: true, rolar: true });
  });
  raizDaHistoria.querySelector("[data-ver-o-estado]")?.addEventListener("click", () => {
    escolherComAviso(null, { guardarNoEndereco: true, rolar: false });
    raizDaHistoria.scrollIntoView({ behavior: comportamentoDaRolagem() });
  });
  window.addEventListener("popstate", () =>
    escolherComAviso(lerEnderecoDaPagina(), { guardarNoEndereco: false, rolar: false }),
  );
  const enderecoInicial = lerEnderecoDaPagina();
  if (enderecoInicial) escolherComAviso(enderecoInicial, { guardarNoEndereco: false, rolar: false });
}

function descreverResultado(endereco: string | null, historia: HistoriaDoMunicipio | null): string {
  if (historia) return `A história de ${historia.nome} está logo abaixo, junto do mapa.`;
  return endereco === null ? "" : "O município do endereço desta página não foi encontrado. Escolha um pelo nome.";
}

/** Escreve o aviso junto da busca e, se for uma falha, também junto do mapa da história. */
function avisar(texto: string): void {
  const avisoDaBusca = document.querySelector<HTMLElement>("[data-aviso-da-escolha]");
  const avisoDoMapa = document.querySelector<HTMLElement>("[data-aviso-da-historia]");
  if (avisoDaBusca) avisoDaBusca.textContent = texto;
  if (avisoDoMapa) avisoDoMapa.textContent = texto === AVISO_SEM_DADOS ? texto : "";
}

async function listarMunicipios(): Promise<MunicipioParaEscolha[]> {
  const dados = await obterDadosDoMapa();
  return dados.camadas.municipios.itens.map((item) => ({
    chave: item.chave,
    nome: item.nome,
    endereco: extrairNomeDoEndereco(item.endereco),
  }));
}

/** História do município daquele endereço; nula quando nenhum município o tem. */
async function baixarHistoria(raizDaHistoria: HTMLElement, endereco: string): Promise<HistoriaDoMunicipio | null> {
  const municipio = (await listarMunicipios()).find((candidato) => candidato.endereco === endereco);
  if (!municipio) return null;
  const enderecoDosMunicipios = raizDaHistoria.dataset.enderecoDosMunicipios ?? "/municipio/";
  const resposta = await fetch(`${enderecoDosMunicipios}${municipio.endereco}/historia.json`);
  if (!resposta.ok) throw new Error(`Falha ao baixar a história de ${municipio.nome}.`);
  return (await resposta.json()) as HistoriaDoMunicipio;
}

/** Mostra os passos do município com os dados dele, ou os esconde quando não há escolha. */
function mostrarHistoria(raizDaHistoria: HTMLElement, historia: HistoriaDoMunicipio | null): void {
  if (historia) preencherPassosDoMunicipio(raizDaHistoria, historia);
  for (const passo of raizDaHistoria.querySelectorAll<HTMLElement>(".passo-do-municipio")) passo.hidden = historia === null;
}

function ligarFormulario(formulario: HTMLFormElement | null, aoEscolher: (endereco: string) => void): void {
  const campo = formulario?.querySelector<HTMLInputElement>("[data-campo-da-escolha]");
  if (!formulario || !campo) return;
  const avisarFalha = (erro: unknown) => {
    console.error("Não foi possível carregar a lista de municípios.", erro);
    avisar(AVISO_SEM_DADOS);
  };
  // As 399 sugestões só são criadas quando a pessoa chega ao campo, para não
  // pesar na abertura da página.
  campo.addEventListener("focus", () => void criarSugestoes(formulario).catch(avisarFalha), { once: true });
  formulario.addEventListener("submit", (evento) => {
    evento.preventDefault();
    buscar(campo.value).catch(avisarFalha);
  });
  // Escolher uma sugestão do autocompletar preenche o nome exato: a escolha vale na hora.
  campo.addEventListener("input", (evento) => {
    if (veioDaSugestao(evento)) escolherPeloNomeExato(campo.value).catch(avisarFalha);
  });

  async function buscar(texto: string): Promise<void> {
    const encontrados = listarPorNome(texto, await listarMunicipios());
    if (encontrados.length === 1) aoEscolher(encontrados[0].endereco);
    else avisar(descreverBuscaSemEscolha(encontrados));
  }

  async function escolherPeloNomeExato(nome: string): Promise<void> {
    const encontrado = (await listarMunicipios()).find((municipio) => municipio.nome === nome);
    if (encontrado) aoEscolher(encontrado.endereco);
  }
}

/** Ao digitar, o navegador informa o tipo da edição; ao aceitar uma sugestão, troca o texto todo. */
function veioDaSugestao(evento: Event): boolean {
  return !(evento instanceof InputEvent) || evento.inputType === "insertReplacementText";
}

async function criarSugestoes(formulario: HTMLFormElement): Promise<void> {
  const nomes = (await listarMunicipios()).map((municipio) => municipio.nome);
  formulario
    .querySelector("[data-sugestoes-da-escolha]")
    ?.replaceChildren(
      ...nomes.toSorted((primeiro, segundo) => primeiro.localeCompare(segundo, "pt-BR")).map((nome) => new Option(nome, nome)),
    );
}

function lerEnderecoDaPagina(): string | null {
  return new URLSearchParams(window.location.search).get(PARAMETRO_DO_ENDERECO);
}

function atualizarEndereco(endereco: string | null): void {
  // Escolher de novo o mesmo município não cria outra entrada no histórico.
  if (endereco === lerEnderecoDaPagina()) return;
  const url = new URL(window.location.href);
  if (endereco) url.searchParams.set(PARAMETRO_DO_ENDERECO, endereco);
  else url.searchParams.delete(PARAMETRO_DO_ENDERECO);
  window.history.pushState({ municipio: endereco }, "", url);
}
