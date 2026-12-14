/**
 * Junta, na construção do site, o que a história da página inicial precisa:
 * as formas do mapa, o nome e os valores de cada município ano a ano (para a
 * dica e para a linha do tempo) e os conjuntos acima do limite de DEC. O
 * navegador recebe tudo pronto no HTML.
 */
import { carregarRanking } from "../dados/carregar.ts";
import { encontrarFaixa } from "../mapa/faixas.ts";
import { formatarValorDoIndicador, montarRotulosDasFaixas } from "../mapa/indicadores.ts";
import { obterMapaMontado } from "../mapa/montagem.ts";
import { escreverFaixasDeCadaAno } from "./linha_do_tempo.ts";

// Indicador da história: interrupções por mil unidades consumidoras.
const POSICAO_DO_INDICADOR_DA_HISTORIA = 0;

export interface MunicipioDaHistoria {
  chave: string;
  nome: string;
  desenho: string;
  endereco: string;
  /** Faixa de cor de cada ano, no formato de ``escreverFaixasDeCadaAno``. */
  faixasDeCadaAno: string;
  /** Valor de cada ano já escrito para a dica, separado por "|". */
  valoresDeCadaAno: string;
}

export interface HistoriaMontada {
  largura: number;
  altura: number;
  municipios: MunicipioDaHistoria[];
  conjuntosAcimaDoLimite: { chave: string; desenho: string }[];
  anoDeReferencia: number;
  quantidadeAcimaDoLimite: number;
  quantidadeDeConjuntos: number;
  anos: number[];
  posicaoDoAnoDeReferencia: number;
  rotulosDasFaixas: string[];
  nomeDoIndicador: string;
}

let historiaMontada: HistoriaMontada | undefined;

export function obterHistoriaMontada(): HistoriaMontada {
  historiaMontada ??= montarHistoria();
  return historiaMontada;
}

function montarHistoria(): HistoriaMontada {
  const { dados, malhaDosMunicipios, formasDosConjuntos } = obterMapaMontado();
  const ranking = carregarRanking();
  const indicador = dados.camadas.municipios.indicadores[POSICAO_DO_INDICADOR_DA_HISTORIA];
  const itemPorChave = new Map(dados.camadas.municipios.itens.map((item) => [item.chave, item]));
  const codigosAcimaDoLimite = new Set(
    ranking.conjuntos
      .filter((conjunto) => (conjunto.razao_de_dec ?? 0) > 1)
      .map((conjunto) => String(conjunto.codigo_do_conjunto)),
  );
  const semValores = dados.anos.map(() => null);

  return {
    largura: malhaDosMunicipios.largura,
    altura: malhaDosMunicipios.altura,
    municipios: malhaDosMunicipios.formas.map((forma) => {
      const item = itemPorChave.get(forma.chave);
      const valores = item?.valores[POSICAO_DO_INDICADOR_DA_HISTORIA] ?? semValores;
      return {
        chave: forma.chave,
        nome: item?.nome ?? "",
        desenho: forma.desenho,
        endereco: item?.endereco ?? "",
        faixasDeCadaAno: escreverFaixasDeCadaAno(valores.map((valor) => encontrarFaixa(valor, indicador.limites))),
        valoresDeCadaAno: valores.map((valor) => formatarValorDoIndicador(indicador.tipo, valor)).join("|"),
      };
    }),
    conjuntosAcimaDoLimite: formasDosConjuntos
      .filter((forma) => codigosAcimaDoLimite.has(forma.chave))
      .map(({ chave, desenho }) => ({ chave, desenho })),
    anoDeReferencia: ranking.ano_de_referencia,
    quantidadeAcimaDoLimite: codigosAcimaDoLimite.size,
    quantidadeDeConjuntos: ranking.conjuntos.length,
    anos: dados.anos,
    posicaoDoAnoDeReferencia: dados.posicaoDoAnoInicial,
    rotulosDasFaixas: montarRotulosDasFaixas(indicador.limites, indicador.tipo),
    nomeDoIndicador: `${indicador.titulo} ${indicador.complemento}`,
  };
}
