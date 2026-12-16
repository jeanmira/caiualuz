# Licença dos dados

Este repositório tem duas licenças, para coisas diferentes:

| O quê | Licença |
|---|---|
| Código (programas em `src/`, `site/`, `tests/` e configuração) | PolyForm Noncommercial License 1.0.0, em [LICENSE.md](LICENSE.md) |
| Dados derivados da ANEEL (`data/processed/` e os arquivos de dados servidos pelo site, como `mapa/dados.json` e `mapa/conjuntos.json`) | Open Database License (ODbL) 1.0 |

## Dados derivados da ANEEL: ODbL 1.0

Os arquivos de `data/processed/` e os arquivos de dados publicados pelo site
formam um banco de dados derivado de bases da Agência Nacional de Energia
Elétrica (ANEEL), publicadas no Portal de Dados Abertos da ANEEL
(<https://dadosabertos.aneel.gov.br/>) sob a Open Database License 1.0.

Por isso, este banco de dados derivado também é disponibilizado sob a **Open
Database License (ODbL) v1.0**. O texto oficial da licença está em
<https://opendatacommons.org/licenses/odbl/1-0/>. Os direitos sobre o conteúdo
individual de cada registro seguem a Database Contents License (DbCL) v1.0,
<https://opendatacommons.org/licenses/dbcl/1-0/>, como prevê a ODbL.

Em resumo (o texto oficial é o que vale):

- você pode copiar, distribuir, usar, adaptar e produzir obras a partir destes
  dados, **inclusive para fins comerciais**;
- deve dar o crédito à fonte, como abaixo;
- se compartilhar publicamente uma versão adaptada do banco de dados, deve
  mantê-la sob a ODbL;
- não pode restringir o acesso a esse banco de dados com medidas técnicas sem
  oferecer também uma versão sem restrição.

A licença PolyForm Noncommercial do código **não** se aplica a estes dados.

### Crédito

> Contém dados da ANEEL, disponibilizados sob a licença ODbL 1.0. Fonte: Agência
> Nacional de Energia Elétrica, Portal de Dados Abertos
> (https://dadosabertos.aneel.gov.br/). Processamento: projeto Caiu a Luz
> (https://github.com/jeanmira/caiualuz).

Conjuntos de dados da ANEEL usados, todos sob ODbL conforme o cadastro do
portal (consultado em 13/12/2026):

- Indicadores coletivos de continuidade (DEC e FEC):
  <https://dadosabertos.aneel.gov.br/dataset/indicadores-coletivos-de-continuidade-dec-e-fec>
- Interrupções de energia elétrica nas redes de distribuição:
  <https://dadosabertos.aneel.gov.br/dataset/interrupcoes-de-energia-eletrica-nas-redes-de-distribuicao>
- Indicadores de qualidade por município:
  <https://dadosabertos.aneel.gov.br/dataset/indqual-municipio>
- Autos de infração: <https://dadosabertos.aneel.gov.br/dataset/auto-de-infracao>

## Outros dados dentro de `data/processed/`

Alguns arquivos também trazem dados de outras fontes, usados com crédito. Quando
a fonte não declara uma licença, vale a regra geral de livre utilização dos dados
do Poder Executivo federal (Decreto nº 8.777/2016, arts. 3º, IV, e 4º):

- contorno dos conjuntos elétricos: ANEEL, Base de Dados Geográfica da
  Distribuidora (BDGD), <https://dadosabertos-aneel.opendata.arcgis.com/>;
- clima: INMET, dados históricos das estações automáticas,
  <https://portal.inmet.gov.br/dadoshistoricos> (detalhe abaixo);
- malha municipal e população: IBGE, <https://www.ibge.gov.br/>. A malha é
  publicada sob licença compatível com
  [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). A cópia dos arquivos,
  com a origem, a data e o crédito, está em
  [data/referencia/ibge](data/referencia/ibge/FONTE.md).

Esses arquivos seguem disponibilizados junto do banco de dados sob ODbL, sem
restrição adicional do projeto, mantidos os créditos acima.

### Clima: INMET

> Dados meteorológicos: Instituto Nacional de Meteorologia (INMET), dados
> históricos das estações automáticas
> (<https://portal.inmet.gov.br/dadoshistoricos>). Processamento: projeto Caiu a
> Luz.

Consulta feita em 15/12/2026 às páginas oficiais do INMET:

- **Licença:** nenhuma das páginas consultadas declara uma licença ou um termo de
  uso para os dados: [dados históricos](https://portal.inmet.gov.br/dadoshistoricos),
  [BDMEP](https://bdmep.inmet.gov.br/) (tela inicial) e
  [Sobre o INMET](https://portal.inmet.gov.br/sobre).
- **Acesso e responsabilidade:** a página
  [Saiba como acessar os dados meteorológicos disponíveis no site do Inmet](https://portal.inmet.gov.br/noticias/saiba-como-acessar-os-dados-meteorol%C3%B3gicos-dispon%C3%ADveis-no-site-do-inmet),
  de 26/06/2024, informa que os dados "são públicos e podem ser acessados
  gratuitamente" e que "o uso e aplicação desses dados é de responsabilidade do
  usuário".
- **Qualidade:** a mesma página informa que "os dados das estações automáticas são
  brutos e não passam por um processo de consistência (validação)".
- **Regra geral:** o [Decreto nº 8.777/2016](https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2016/decreto/d8777.htm)
  trata da livre utilização dos dados do Poder Executivo federal (art. 4º) e
  define dados abertos como os que podem ser usados com crédito à autoria ou à
  fonte (art. 2º, III). Ele não cita o INMET pelo nome.

O projeto não redistribui os arquivos do INMET: publica só contagens, médias e
classificações de dias calculadas a partir deles, sempre com o crédito acima. Se
o INMET publicar uma licença, vale o que ela disser.

## Obras produzidas

Páginas, mapas e gráficos feitos com estes dados são obras
produzidas ("Produced Works", seção 4.5 da ODbL) e trazem o aviso: "Contém
dados da ANEEL, disponibilizados sob a licença ODbL 1.0."
