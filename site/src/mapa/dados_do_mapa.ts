/**
 * Monta os dados compactos do mapa a partir dos arquivos do pipeline.
 *
 * Os valores são arredondados aqui, uma única vez. A cor de cada forma é
 * sempre calculada a partir do valor arredondado, para que o SVG pintado na
 * construção e o mapa repintado no navegador nunca discordem.
 */
import { AVISO_DO_ANO_PARCIAL, AVISO_DO_FORMATO_NOVO } from "../dados/anos_parciais.ts";
import { descreverMotivoDaFaltaDeCobertura } from "../dados/cobertura.ts";
import type { ConjuntoDoMapa, IndicadoresDoMapaEmUmAno, Mapa } from "../dados/tipos.ts";
import { formatarData } from "../formatacao.ts";
import { calcularLimitesDasFaixas } from "./faixas.ts";
import {
  type ChaveDaCamada,
  type DefinicaoDoIndicador,
  INDICADORES_DE_CADA_CAMADA,
  montarRotulosDasFaixas,
} from "./indicadores.ts";
import type { CamadaDoMapa, DadosDoMapa, IndicadorDoMapa, ItemDoMapa, ValorDoMapa } from "./tipos.ts";

export const QUANTIDADE_DE_FAIXAS = 6;

/** Linha anual de um município ou de um conjunto; os indicadores são lidos pelo nome do campo. */
interface LinhaDeUmAno {
  ano: number;
}

interface Enderecos {
  doMunicipio: (enderecoDaPagina: string) => string;
  /** Devolve ``null`` para os conjuntos que não estão no ranking (extintos antes do ano de referência). */
  doConjunto: (codigoDoConjunto: number) => string | null;
}

export function montarDadosDoMapa(mapa: Mapa, enderecos: Enderecos, coberturaMinima: number): DadosDoMapa {
  const anosCompletos = mapa.anos.filter((ano) => !mapa.anos_incompletos.includes(ano));
  const municipios = mapa.municipios.map((municipio) => ({
    chave: municipio.codigo_ibge,
    nome: municipio.nome,
    endereco: enderecos.doMunicipio(municipio.endereco_da_pagina),
    descricao:
      `${municipio.conjuntos.length === 1 ? "Conjunto elétrico" : "Conjuntos elétricos"}: ` +
      `${municipio.conjuntos.join(", ")} (${municipio.distribuidoras.join(", ")})`,
    linhas: municipio.indicadores_por_ano satisfies IndicadoresDoMapaEmUmAno[],
  }));
  const conjuntos = mapa.conjuntos.map((conjunto: ConjuntoDoMapa) => ({
    chave: String(conjunto.codigo_do_conjunto),
    nome: conjunto.nome_do_conjunto,
    endereco: enderecos.doConjunto(conjunto.codigo_do_conjunto),
    descricao:
      `${conjunto.sigla_da_distribuidora}. Atende: ${conjunto.municipios_atendidos.join(", ")}`,
    linhas: conjunto.indicadores_por_ano,
  }));
  return {
    anos: mapa.anos,
    anosIncompletos: mapa.anos_incompletos,
    posicaoDoAnoInicial: mapa.anos.indexOf(anosCompletos.at(-1) ?? mapa.anos[0]),
    // Os indicadores da camada de municípios vêm do arquivo de interrupções,
    // que mudou de formato em 2026; os da camada de conjuntos, não.
    avisoDeAnoIncompleto: `${AVISO_DO_FORMATO_NOVO} (dados até ${formatarData(mapa.ultimo_dia_com_interrupcoes)})`,
    avisoDoAnoParcialDosConjuntos: AVISO_DO_ANO_PARCIAL,
    camadas: {
      municipios: explicarFaltaDeCobertura(montarCamada("municipios", municipios, mapa.anos), coberturaMinima),
      conjuntos: montarCamada("conjuntos", conjuntos, mapa.anos),
    },
  };
}

/** O percentual em tempo bom só falta quando a estação mediu pouco no ano: o mapa diz isso. */
function explicarFaltaDeCobertura(camada: CamadaDoMapa, coberturaMinima: number): CamadaDoMapa {
  const dependeDoTempo = INDICADORES_DE_CADA_CAMADA.municipios.map(({ campo }) => campo === "percentual_em_tempo_bom");
  return {
    ...camada,
    indicadores: camada.indicadores.map((indicador, posicao) =>
      dependeDoTempo[posicao] ? { ...indicador, motivoDoSemDado: descreverMotivoDaFaltaDeCobertura(coberturaMinima) } : indicador,
    ),
  };
}

interface ItemComLinhas extends Omit<ItemDoMapa, "valores"> {
  linhas: LinhaDeUmAno[];
}

function montarCamada(chave: ChaveDaCamada, itens: ItemComLinhas[], anos: number[]): CamadaDoMapa {
  const definicoes = INDICADORES_DE_CADA_CAMADA[chave];
  const itensComValores = itens
    .map(({ linhas, ...item }) => ({
      ...item,
      valores: definicoes.map((definicao) => extrairValores(linhas, definicao, anos)),
    }))
    // A tabela abaixo do mapa e as sugestões da busca seguem esta ordem.
    .sort((primeiro, segundo) => primeiro.nome.localeCompare(segundo.nome, "pt-BR"));
  return {
    indicadores: definicoes.map((definicao, posicao) =>
      montarIndicador(definicao, itensComValores.flatMap((item) => item.valores[posicao])),
    ),
    itens: itensComValores,
  };
}

function extrairValores(
  linhas: LinhaDeUmAno[],
  definicao: DefinicaoDoIndicador,
  anos: number[],
): ValorDoMapa[] {
  return anos.map((ano) => {
    // Os indicadores são lidos pelo nome do campo, por isso a linha vira um registro genérico.
    const linha = linhas.find((candidata) => candidata.ano === ano) as Record<string, unknown> | undefined;
    // O campo vem da definição do indicador; se faltar ou não for número, fica "sem dado".
    const valor = linha?.[definicao.campo];
    return typeof valor === "number" ? Math.round(valor * definicao.fator) : null;
  });
}

function montarIndicador(definicao: DefinicaoDoIndicador, valores: ValorDoMapa[]): IndicadorDoMapa {
  const limites =
    definicao.limitesFixos ??
    calcularLimitesDasFaixas(valores, QUANTIDADE_DE_FAIXAS, definicao.passoDasFaixas);
  return {
    titulo: definicao.titulo,
    complemento: definicao.complemento,
    tipo: definicao.tipo,
    notaDoFormatoNovo: definicao.notaDoFormatoNovo,
    limites,
    rotulos: montarRotulosDasFaixas(limites, definicao.tipo),
  };
}
