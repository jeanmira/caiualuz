/**
 * Desenho da malha do mapa durante a construção do site.
 *
 * A malha chega em coordenadas geográficas (longitude e latitude). Aqui ela é
 * simplificada e projetada uma única vez, e o resultado é o texto do atributo
 * ``d`` de cada ``<path>``: o navegador recebe o mapa pronto, sem precisar do
 * d3-geo nem da malha original.
 */
import {
  geoMercator,
  geoPath,
  type GeoProjection,
  type GeoStreamWrapper,
  geoTransform,
} from "d3-geo";
import type { Feature, FeatureCollection, MultiPolygon, Polygon } from "geojson";
import { feature } from "topojson-client";
import { topology } from "topojson-server";
import { filter, filterWeight, presimplify, quantile, simplify } from "topojson-simplify";
import type { GeometryCollection, Topology } from "topojson-specification";

/** Largura do desenho, em unidades do SVG; a altura sai da proporção do estado. */
export const LARGURA_DO_MAPA = 800;

// Uma casa decimal em um desenho de 800 unidades é mais fina que um pixel na
// maioria das telas e deixa o HTML bem menor.
const CASAS_DECIMAIS_DO_DESENHO = 1;

// Fração dos pontos que é mantida, começando pelos de maior importância
// visual. A simplificação é topológica: a divisa entre dois vizinhos continua
// sendo uma linha só, sem frestas nem sobreposições.
const FRACAO_MANTIDA_DOS_MUNICIPIOS = 0.6;
const FRACAO_MANTIDA_DOS_CONJUNTOS = 0.1;

// A quantização junta pontos quase iguais das divisas entre conjuntos, que na
// base geográfica foram desenhados polígono a polígono.
const QUANTIZACAO_DOS_CONJUNTOS = 1e5;

// Os contornos dos conjuntos trazem milhares de anéis minúsculos (frestas e
// ilhas de desenho nas divisas). Anéis menores que esta área, em graus
// quadrados (cerca de um quarto de km²), não aparecem no mapa e são retirados.
const AREA_MINIMA_DE_UM_ANEL_EM_GRAUS_QUADRADOS = 2e-5;

type Contorno = Polygon | MultiPolygon;

export interface FormaDesenhada {
  /** Código do município no IBGE ou código do conjunto elétrico na ANEEL. */
  chave: string;
  /** Conteúdo do atributo ``d`` do ``<path>``. */
  desenho: string;
  /** Posição horizontal do centro, usada para ordenar a entrada do mapa. */
  centroHorizontal: number;
}

export interface MalhaDesenhada {
  largura: number;
  altura: number;
  formas: FormaDesenhada[];
  projecao: GeoProjection;
}

/** Simplifica e projeta a malha dos municípios, ajustando o estado à largura do mapa. */
export function desenharMalhaDosMunicipios(
  malha: Topology,
  propriedadeDaChave: string,
): MalhaDesenhada {
  const municipios = extrairContornos(malha, FRACAO_MANTIDA_DOS_MUNICIPIOS);
  const projecao = geoMercator().fitWidth(LARGURA_DO_MAPA, municipios);
  const [, [, altura]] = geoPath(projecao).bounds(municipios);
  return {
    largura: LARGURA_DO_MAPA,
    altura: Math.ceil(altura),
    formas: desenharFormas(municipios, projecao, propriedadeDaChave),
    projecao,
  };
}

/** Projeta os conjuntos elétricos com a mesma projeção dos municípios, para as camadas coincidirem. */
export function desenharMalhaDosConjuntos(
  conjuntos: FeatureCollection<Contorno>,
  projecao: GeoProjection,
  propriedadeDaChave: string,
): FormaDesenhada[] {
  if (conjuntos.features.length === 0) return [];
  const malha = topology({ conjuntos }, QUANTIZACAO_DOS_CONJUNTOS) as Topology;
  return desenharFormas(
    extrairContornos(malha, FRACAO_MANTIDA_DOS_CONJUNTOS),
    projetarSemRecorteEsferico(projecao),
    propriedadeDaChave,
  );
}

function extrairContornos(malha: Topology, fracaoMantida: number): FeatureCollection<Contorno> {
  // Os tipos do topojson-simplify esperam propriedades não nulas; as do GeoJSON
  // podem ser nulas. A malha é a mesma, só o tipo declarado difere.
  const malhaComPesos = presimplify(malha as unknown as Parameters<typeof presimplify>[0]);
  const malhaComMenosPontos = simplify(malhaComPesos, quantile(malhaComPesos, fracaoMantida));
  const malhaSimplificada = filter(
    malhaComMenosPontos,
    filterWeight(malhaComMenosPontos, AREA_MINIMA_DE_UM_ANEL_EM_GRAUS_QUADRADOS),
  );
  const [nomeDoObjeto] = Object.keys(malhaSimplificada.objects);
  return feature(
    malhaSimplificada,
    malhaSimplificada.objects[nomeDoObjeto] as GeometryCollection,
  ) as FeatureCollection<Contorno>;
}

/**
 * Aplica a projeção ponto a ponto, tratando os contornos como figuras planas.
 *
 * O d3-geo normalmente trabalha sobre a esfera, onde o sentido de um anel diz
 * qual dos dois lados é o "de dentro". Nos contornos dos conjuntos há anéis
 * muito finos que, depois da simplificação, ficam no sentido contrário: sobre
 * a esfera, eles pintariam o planeta inteiro menos a área do conjunto.
 */
function projetarSemRecorteEsferico(projecao: GeoProjection): GeoStreamWrapper {
  return geoTransform({
    point(longitude, latitude) {
      const ponto = projecao([longitude, latitude]);
      if (ponto) this.stream.point(ponto[0], ponto[1]);
    },
  });
}

function desenharFormas(
  contornos: FeatureCollection<Contorno>,
  projecao: GeoProjection | GeoStreamWrapper,
  propriedadeDaChave: string,
): FormaDesenhada[] {
  const desenhar = geoPath(projecao).digits(CASAS_DECIMAIS_DO_DESENHO);
  return contornos.features.flatMap((contorno: Feature<Contorno>) => {
    const desenho = desenhar(contorno);
    // Um contorno pode sumir na simplificação se for menor que um ponto do desenho.
    if (!desenho) return [];
    return [
      {
        chave: String(contorno.properties?.[propriedadeDaChave]),
        desenho,
        centroHorizontal: desenhar.centroid(contorno)[0],
      },
    ];
  });
}
