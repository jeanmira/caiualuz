/**
 * Escolha do município na página inicial: pela busca grande, por um clique no
 * mapa da história ou pelo endereço da página (?municipio=toledo). A escolha
 * vai para o endereço, para poder ser compartilhada, e acompanha os botões
 * voltar e avançar do navegador.
 */
import { encontrarPorNome } from "../../mapa/busca";
import { obterDadosDoMapa } from "../../mapa/dados_no_navegador";
import { EVENTO_DE_ESCOLHER_MUNICIPIO, type PedidoDeEscolha } from "../../mapa/eventos";
import type { HistoriaDoMunicipio } from "../municipio_da_historia";
import { extrairNomeDoEndereco } from "./interacao_da_historia";
import { preencherPassosDoMunicipio } from "./passos_do_municipio";

const PARAMETRO_DO_ENDERECO = "municipio";

export interface EscolhaDoMunicipio {
  chaveEscolhida(): string | null;
}

interface OpcoesDaEscolha {
  raizDaHistoria: HTMLElement;
  formulario: HTMLFormElement | null;
  /** Chamado depois que a escolha muda e os passos já foram mostrados ou escondidos. */
  aoMudar: (rolarAteOMunicipio: boolean) => void;
}

interface MunicipioParaEscolha {
  chave: string;
  nome: string;
  endereco: string;
}

export async function ligarEscolhaDoMunicipio(opcoes: OpcoesDaEscolha): Promise<EscolhaDoMunicipio> {
  const { raizDaHistoria, formulario, aoMudar } = opcoes;
  const dados = await obterDadosDoMapa();
  const municipios: MunicipioParaEscolha[] = dados.camadas.municipios.itens.map((item) => ({
    chave: item.chave,
    nome: item.nome,
    endereco: extrairNomeDoEndereco(item.endereco),
  }));
  let chave: string | undefined;

  async function escolher(endereco: string | null, { guardarNoEndereco, rolar }: { guardarNoEndereco: boolean; rolar: boolean }) {
    const municipio = municipios.find((candidato) => candidato.endereco === endereco);
    if (municipio) preencherPassosDoMunicipio(raizDaHistoria, await baixarHistoria(raizDaHistoria, municipio));
    chave = municipio?.chave;
    mostrarPassosDoMunicipio(raizDaHistoria, municipio !== undefined);
    if (guardarNoEndereco) atualizarEndereco(municipio?.endereco);
    aoMudar(rolar && municipio !== undefined);
  }

  function escolherComAviso(endereco: string | null, guardar: boolean, rolar: boolean): void {
    escolher(endereco, { guardarNoEndereco: guardar, rolar }).catch((erro: unknown) => {
      console.error("Não foi possível mostrar a história do município.", erro);
    });
  }

  ligarFormulario(formulario, municipios, (endereco) => escolherComAviso(endereco, true, true));
  document.addEventListener(EVENTO_DE_ESCOLHER_MUNICIPIO, (evento) => {
    escolherComAviso((evento as CustomEvent<PedidoDeEscolha>).detail.endereco, true, true);
  });
  raizDaHistoria.querySelector("[data-ver-o-estado]")?.addEventListener("click", () => {
    escolherComAviso(null, true, false);
    raizDaHistoria.scrollIntoView({ behavior: "smooth" });
  });
  window.addEventListener("popstate", () => escolherComAviso(lerEnderecoDaPagina(), false, false));
  const enderecoInicial = lerEnderecoDaPagina();
  if (enderecoInicial) escolherComAviso(enderecoInicial, false, false);
  return { chaveEscolhida: () => chave ?? null };
}

async function baixarHistoria(raizDaHistoria: HTMLElement, municipio: MunicipioParaEscolha): Promise<HistoriaDoMunicipio> {
  const enderecoDosMunicipios = raizDaHistoria.dataset.enderecoDosMunicipios ?? "/municipio/";
  const resposta = await fetch(`${enderecoDosMunicipios}${municipio.endereco}/historia.json`);
  if (!resposta.ok) throw new Error(`Falha ao baixar a história de ${municipio.nome}.`);
  return (await resposta.json()) as HistoriaDoMunicipio;
}

function mostrarPassosDoMunicipio(raizDaHistoria: HTMLElement, visiveis: boolean): void {
  for (const passo of raizDaHistoria.querySelectorAll<HTMLElement>(".passo-do-municipio")) passo.hidden = !visiveis;
}

function ligarFormulario(
  formulario: HTMLFormElement | null,
  municipios: MunicipioParaEscolha[],
  aoEscolher: (endereco: string) => void,
): void {
  if (!formulario) return;
  const campo = formulario.querySelector<HTMLInputElement>("[data-campo-da-escolha]");
  // As 399 sugestões só são criadas quando a pessoa chega ao campo, para não
  // pesar na abertura da página.
  const criarSugestoes = () =>
    formulario.querySelector("[data-sugestoes-da-escolha]")?.replaceChildren(
      ...municipios
        .map((municipio) => municipio.nome)
        .toSorted((primeiro, segundo) => primeiro.localeCompare(segundo, "pt-BR"))
        .map((nome) => new Option(nome, nome)),
    );
  campo?.addEventListener("focus", criarSugestoes, { once: true });
  const aviso = formulario.querySelector<HTMLElement>("[data-aviso-da-escolha]");
  const buscar = () => {
    const encontrado = encontrarPorNome(campo?.value ?? "", municipios);
    if (aviso) aviso.textContent = encontrado ? "" : "Nenhum município com esse nome.";
    if (encontrado) aoEscolher(encontrado.endereco);
  };
  formulario.addEventListener("submit", (evento) => {
    evento.preventDefault();
    buscar();
  });
  // Escolher uma sugestão do autocompletar preenche o nome exato: a escolha vale na hora.
  campo?.addEventListener("input", () => {
    if (municipios.some((municipio) => municipio.nome === campo.value)) buscar();
  });
}

function lerEnderecoDaPagina(): string | null {
  return new URLSearchParams(window.location.search).get(PARAMETRO_DO_ENDERECO);
}

function atualizarEndereco(endereco: string | undefined): void {
  const url = new URL(window.location.href);
  if (endereco) url.searchParams.set(PARAMETRO_DO_ENDERECO, endereco);
  else url.searchParams.delete(PARAMETRO_DO_ENDERECO);
  window.history.pushState({ municipio: endereco ?? null }, "", url);
}
