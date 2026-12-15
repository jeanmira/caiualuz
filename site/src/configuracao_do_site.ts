/**
 * Textos que identificam o site.
 *
 * Para renomear o site, altere apenas este arquivo.
 */

export const NOME_DO_SITE = "Caiu a Luz";

export const DESCRICAO_DO_SITE =
  "Mapa da frequência e da duração das interrupções de energia elétrica nos municípios do Paraná, " +
  "com dados públicos da ANEEL, do INMET e do IBGE.";

export const AVISO_DE_INDEPENDENCIA =
  "Este site é independente e não oficial. Não tem vínculo com as distribuidoras, " +
  "com a ANEEL, o INMET, o IBGE nem com qualquer outro órgão público. Os dados são publicados por esses " +
  "órgãos, podem conter erros e ser revisados por eles; o ano corrente é parcial, e a estação do INMET " +
  "pode ficar a dezenas de quilômetros do município. Os números deste site são calculados a partir desses " +
  "arquivos e também podem conter erros; em caso de divergência, vale a fonte original.";

export const PAGINAS_DO_MENU = [
  { titulo: "Início", caminho: "/" },
  { titulo: "Ranking", caminho: "/ranking/" },
  { titulo: "Clima", caminho: "/clima/" },
  { titulo: "Metodologia e fontes", caminho: "/metodologia/" },
  { titulo: "Seus direitos", caminho: "/seus-direitos/" },
  { titulo: "Sobre", caminho: "/sobre/" },
];

/** Aviso exigido pela licença ODbL em toda obra feita com os dados da ANEEL. */
export const AVISO_DA_LICENCA_DA_ANEEL =
  "Contém dados da ANEEL, disponibilizados sob a licença ODbL 1.0.";

export const ENDERECO_DA_LICENCA_ODBL = "https://opendatacommons.org/licenses/odbl/1-0/";

export const ENDERECO_DO_REPOSITORIO = "https://github.com/jeanmira/caiualuz";
