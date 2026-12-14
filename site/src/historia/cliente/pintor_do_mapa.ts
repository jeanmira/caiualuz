/**
 * Pinta o mapa da história. Fora da linha do tempo, valem as cores do ano de
 * referência que já vêm no HTML (classes de faixa). Na linha do tempo, a cor
 * de cada município é interpolada entre um ano e o seguinte conforme a
 * rolagem, sem nunca passar pelo cinza; o número do ano troca com uma
 * transição curta.
 */
import { gsap } from "gsap";

import { lerFaixasDeCadaAno, separarProgresso } from "../linha_do_tempo";

interface CoresDoMapa {
  faixas: string[];
  semDado: string;
}

export interface PintorDoMapa {
  /** Progresso contínuo entre o primeiro ano (0) e o último (quantidade de anos - 1). */
  pintarProgresso(progresso: number): void;
  voltarAoAnoDeReferencia(): void;
  limpar(): void;
}

export interface ElementosDoPintor {
  desenho: SVGSVGElement;
  municipios: SVGPathElement[];
  numeroDoAno: HTMLElement;
  avisoDoAno: HTMLElement;
  itensDosAnos?: HTMLElement[];
}

const CLASSE_DE_COR_PELA_ROLAGEM = "cor-pela-rolagem";

export function criarPintorDoMapa(elementos: ElementosDoPintor, anos: string[], duracaoDaTroca: number): PintorDoMapa {
  const anosDoFormatoNovo = (elementos.desenho.dataset.anosDoFormatoNovo ?? "").split(" ");
  const anoDeReferencia = elementos.numeroDoAno.textContent ?? "";
  const coresDeCadaMunicipio = lerCoresDeCadaMunicipio(elementos);
  let anoMostrado = anoDeReferencia;

  function mostrarAno(ano: string): void {
    if (ano === anoMostrado) return;
    anoMostrado = ano;
    elementos.numeroDoAno.textContent = ano;
    elementos.avisoDoAno.hidden = !anosDoFormatoNovo.includes(ano);
    elementos.itensDosAnos?.forEach((item, posicao) => item.classList.toggle("ano-atual", anos[posicao] === ano));
    gsap.fromTo(
      elementos.numeroDoAno,
      { opacity: 0.35, y: 8 },
      { opacity: 1, y: 0, duration: duracaoDaTroca, overwrite: "auto" },
    );
  }

  return {
    pintarProgresso(progresso) {
      const { anterior, seguinte, fracao, maisProximo } = separarProgresso(progresso, anos.length);
      elementos.desenho.classList.add(CLASSE_DE_COR_PELA_ROLAGEM);
      for (const [forma, coresDosAnos] of coresDeCadaMunicipio) {
        forma.style.fill = gsap.utils.interpolate(coresDosAnos[anterior], coresDosAnos[seguinte], fracao);
      }
      mostrarAno(anos[maisProximo]);
    },
    voltarAoAnoDeReferencia() {
      // Sem a classe, a transição do CSS leva cada cor de volta ao ano de referência.
      apagarCoresPelaRolagem(elementos.desenho, coresDeCadaMunicipio.keys());
      mostrarAno(anoDeReferencia);
    },
    limpar() {
      apagarCoresPelaRolagem(elementos.desenho, coresDeCadaMunicipio.keys());
      elementos.numeroDoAno.textContent = anoDeReferencia;
      elementos.avisoDoAno.hidden = true;
      anoMostrado = anoDeReferencia;
    },
  };
}

/** Cor de cada ano para cada município; ano sem dado recebe a cor de "sem dado". */
function lerCoresDeCadaMunicipio({ desenho, municipios }: ElementosDoPintor): Map<SVGPathElement, string[]> {
  const cores = JSON.parse(desenho.dataset.cores ?? '{"faixas":[],"semDado":"#3d3846"}') as CoresDoMapa;
  const corDaFaixa = (faixa: number | null | undefined) =>
    faixa === null || faixa === undefined ? cores.semDado : (cores.faixas[faixa] ?? cores.semDado);
  return new Map(municipios.map((forma) => [forma, lerFaixasDeCadaAno(forma.dataset.faixas ?? "").map(corDaFaixa)]));
}

function apagarCoresPelaRolagem(desenho: SVGSVGElement, formas: Iterable<SVGPathElement>): void {
  desenho.classList.remove(CLASSE_DE_COR_PELA_ROLAGEM);
  for (const forma of formas) forma.style.removeProperty("fill");
}
