/**
 * Textos que identificam o site.
 *
 * O nome é provisório: para renomear o site, altere apenas este arquivo.
 */

export const NOME_DO_SITE = "Cadê a luz?";

export const DESCRICAO_DO_SITE =
  "Mapa da frequência e da duração das interrupções de energia elétrica nos municípios do Paraná, " +
  "com dados públicos da ANEEL, do INMET e do IBGE.";

export const AVISO_DE_INDEPENDENCIA =
  "Este site é independente e não oficial. Não tem vínculo com as distribuidoras, " +
  "com a ANEEL, o INMET, o IBGE nem com qualquer outro órgão público. Os números são calculados a partir " +
  "de dados abertos e podem conter erros; em caso de dúvida, vale a fonte original.";

export const PAGINAS_DO_MENU = [
  { titulo: "Início", caminho: "/" },
  { titulo: "Ranking", caminho: "/ranking/" },
  { titulo: "Clima severo × tempo bom", caminho: "/clima/" },
  { titulo: "Metodologia e fontes", caminho: "/metodologia/" },
  { titulo: "Seus direitos", caminho: "/seus-direitos/" },
];

/**
 * Canal público para pedidos de correção, manifestações e dúvidas. Um canal
 * aberto deixa o pedido e a resposta registrados, com data, para qualquer
 * pessoa conferir.
 */
export const ENDERECO_PARA_CONTATO = "https://github.com/jeanmira/caiualuz/issues";

/** Prazo, em dias úteis, para a primeira resposta a um pedido de correção. */
export const PRAZO_DE_RESPOSTA_EM_DIAS_UTEIS = 10;

export const PAGINAS_DO_RODAPE = [
  { titulo: "Correções e manifestações", caminho: "/correcoes/" },
  { titulo: "Termos de uso", caminho: "/termos/" },
  { titulo: "Privacidade", caminho: "/privacidade/" },
];
