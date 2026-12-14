/**
 * Junta, na construção do site, o que a história da página inicial precisa:
 * as formas do mapa, as faixas de cor de cada ano, os conjuntos acima do
 * limite e os números de Toledo. O navegador recebe tudo pronto no HTML.
 */
import {
  carregarDadosDasDistribuidoras,
  carregarMunicipio,
  carregarRanking,
} from "../dados/carregar.ts";
import { enderecoDoMunicipio } from "../enderecos.ts";
import { encontrarFaixa } from "../mapa/faixas.ts";
import { montarRotulosDasFaixas } from "../mapa/indicadores.ts";
import { obterMapaMontado } from "../mapa/montagem.ts";
import { type Caixa, calcularCaixaDoDesenho } from "./geometria.ts";
import { escreverFaixasDeCadaAno } from "./linha_do_tempo.ts";

/** Município que conduz a história. Trocar aqui troca o exemplo da página inicial inteira. */
export const ENDERECO_DO_MUNICIPIO_DA_HISTORIA = "toledo";

// Indicador usado na linha do tempo: interrupções por mil unidades consumidoras.
const POSICAO_DO_INDICADOR_DA_LINHA_DO_TEMPO = 0;

export interface MunicipioDaHistoria {
  chave: string;
  desenho: string;
  /** Faixa de cor de cada ano, no formato de ``escreverFaixasDeCadaAno``. */
  faixasDeCadaAno: string;
  /** De 0 a 1: quanto mais longe do município da história, mais tarde ele acende. */
  atrasoDaOnda: number;
}

export interface ConjuntoNoAnoDeReferencia {
  nome: string;
  dec: number;
  limiteDeDec: number;
  fec: number;
  limiteDeFec: number;
  parcelaDasInterrupcoes: number;
}

export interface HistoriaMontada {
  largura: number;
  altura: number;
  municipios: MunicipioDaHistoria[];
  conjuntosAcimaDoLimite: { chave: string; desenho: string }[];
  anoDeReferencia: number;
  quantidadeAcimaDoLimite: number;
  quantidadeDeConjuntos: number;
  municipioDaHistoria: {
    chave: string;
    nome: string;
    desenho: string;
    caixa: Caixa;
    endereco: string;
    conjuntos: ConjuntoNoAnoDeReferencia[];
    valoresDeCadaAno: { ano: number; valor: number | null; incompleto: boolean }[];
  };
  anos: number[];
  rotulosDasFaixas: string[];
  totalDeInterrupcoesNoEstado: number;
}

let historiaMontada: HistoriaMontada | undefined;

export function obterHistoriaMontada(): HistoriaMontada {
  historiaMontada ??= montarHistoria();
  return historiaMontada;
}

function montarHistoria(): HistoriaMontada {
  const { dados, malhaDosMunicipios, formasDosConjuntos } = obterMapaMontado();
  const ranking = carregarRanking();
  const dadosDoMunicipio = carregarMunicipio(ENDERECO_DO_MUNICIPIO_DA_HISTORIA);
  const chaveDoMunicipio = dadosDoMunicipio.municipio.codigo_ibge;
  const indicador = dados.camadas.municipios.indicadores[POSICAO_DO_INDICADOR_DA_LINHA_DO_TEMPO];
  const itemPorChave = new Map(dados.camadas.municipios.itens.map((item) => [item.chave, item]));

  const formaDoMunicipio = malhaDosMunicipios.formas.find((forma) => forma.chave === chaveDoMunicipio);
  if (!formaDoMunicipio) throw new Error(`Município da história sem forma no mapa: ${chaveDoMunicipio}.`);
  const caixaDoMunicipio = calcularCaixaDoDesenho(formaDoMunicipio.desenho);
  const medirAtraso = criarMedidorDeAtraso(caixaDoMunicipio, malhaDosMunicipios.largura);

  const codigosAcimaDoLimite = new Set(
    ranking.conjuntos
      .filter((conjunto) => conjunto.razao_de_dec > 1)
      .map((conjunto) => String(conjunto.codigo_do_conjunto)),
  );

  return {
    largura: malhaDosMunicipios.largura,
    altura: malhaDosMunicipios.altura,
    municipios: malhaDosMunicipios.formas.map((forma) => ({
      chave: forma.chave,
      desenho: forma.desenho,
      faixasDeCadaAno: escreverFaixasDeCadaAno(
        (itemPorChave.get(forma.chave)?.valores[POSICAO_DO_INDICADOR_DA_LINHA_DO_TEMPO] ?? dados.anos.map(() => null)).map(
          (valor) => encontrarFaixa(valor, indicador.limites),
        ),
      ),
      atrasoDaOnda: medirAtraso(calcularCaixaDoDesenho(forma.desenho)),
    })),
    conjuntosAcimaDoLimite: formasDosConjuntos
      .filter((forma) => codigosAcimaDoLimite.has(forma.chave))
      .map(({ chave, desenho }) => ({ chave, desenho })),
    anoDeReferencia: ranking.ano_de_referencia,
    quantidadeAcimaDoLimite: codigosAcimaDoLimite.size,
    quantidadeDeConjuntos: ranking.conjuntos.length,
    municipioDaHistoria: {
      chave: chaveDoMunicipio,
      nome: dadosDoMunicipio.municipio.nome,
      desenho: formaDoMunicipio.desenho,
      caixa: caixaDoMunicipio,
      endereco: enderecoDoMunicipio(dadosDoMunicipio.municipio.endereco_da_pagina),
      conjuntos: dadosDoMunicipio.conjuntos.flatMap((conjunto) => {
        const doAno = conjunto.indicadores_por_ano.find((linha) => linha.ano === ranking.ano_de_referencia);
        if (!doAno || doAno.dec === null || doAno.limite_de_dec === null) return [];
        return [
          {
            nome: conjunto.nome_do_conjunto,
            dec: doAno.dec,
            limiteDeDec: doAno.limite_de_dec,
            fec: doAno.fec ?? 0,
            limiteDeFec: doAno.limite_de_fec ?? 0,
            parcelaDasInterrupcoes: conjunto.parcela_das_interrupcoes,
          },
        ];
      }),
      valoresDeCadaAno: dados.anos.map((ano, posicao) => ({
        ano,
        valor: itemPorChave.get(chaveDoMunicipio)?.valores[POSICAO_DO_INDICADOR_DA_LINHA_DO_TEMPO][posicao] ?? null,
        incompleto: dados.anosIncompletos.includes(ano),
      })),
    },
    anos: dados.anos,
    rotulosDasFaixas: montarRotulosDasFaixas(indicador.limites, indicador.tipo),
    totalDeInterrupcoesNoEstado: carregarDadosDasDistribuidoras().interrupcoes_por_ano.reduce(
      (soma, ano) => soma + ano.quantidade,
      0,
    ),
  };
}

/**
 * A onda de entrada começa no município da história e se espalha pelo estado:
 * o atraso de cada forma é a distância até ele, dividida pela maior distância
 * possível no desenho.
 */
function criarMedidorDeAtraso(caixaDeOrigem: Caixa, larguraDoDesenho: number): (caixa: Caixa) => number {
  const origem = calcularCentro(caixaDeOrigem);
  return (caixa) => {
    const centro = calcularCentro(caixa);
    const distancia = Math.hypot(centro.x - origem.x, centro.y - origem.y);
    return Math.min(1, Math.round((distancia / larguraDoDesenho) * 100) / 100);
  };
}

function calcularCentro(caixa: Caixa): { x: number; y: number } {
  return { x: caixa.x + caixa.largura / 2, y: caixa.y + caixa.altura / 2 };
}
