<div align="center">

# Caiu a Luz

**As quedas de energia do Paraná em dados públicos.**

[![Integração contínua](https://github.com/jeanmira/caiualuz/actions/workflows/integracao-continua.yml/badge.svg?branch=main)](https://github.com/jeanmira/caiualuz/actions/workflows/integracao-continua.yml)
[![Segurança](https://github.com/jeanmira/caiualuz/actions/workflows/seguranca.yml/badge.svg?branch=main)](https://github.com/jeanmira/caiualuz/actions/workflows/seguranca.yml)
[![OpenSSF Scorecard](https://api.scorecard.dev/projects/github.com/jeanmira/caiualuz/badge)](https://scorecard.dev/viewer/?uri=github.com/jeanmira/caiualuz)
![Cobertura mínima](https://img.shields.io/badge/cobertura_m%C3%ADnima-90%25-informational)
[![Licença do código: PolyForm Noncommercial](https://img.shields.io/badge/c%C3%B3digo-PolyForm%20Noncommercial%201.0.0-orange)](LICENSE.md)
[![Licença dos dados: ODbL](https://img.shields.io/badge/dados-ODbL%201.0-2ea44f)](LICENSE-DATA.md)

</div>

- **O que é:** um site que mostra quantas vezes e por quanto tempo falta energia nos 399 municípios do Paraná, com dados oficiais da ANEEL, do INMET e do IBGE.
- **O que foi feito:** um pipeline que trata 2.931.931 interrupções de 2020 a 2025, um mapa interativo e uma segunda implementação independente que confere [152.216 valores, sem divergência](#verificação-dos-dados).
- **Stack:** Python (pandas, Pandera, DuckDB), TypeScript, Astro, D3, GSAP, pytest, Playwright e GitHub Actions.

<div align="center">

<a href="docs/capturas/demo-completa.mp4"><img src="docs/capturas/demo-readme.gif" width="800" alt="Demonstração do site: o mapa do Paraná, colorido pelo número de interrupções por mil unidades consumidoras, acompanha a rolagem; os 35 conjuntos elétricos acima do limite de DEC aparecem hachurados e a linha do tempo pinta o estado ano a ano. A pessoa digita Toledo na busca, o mapa aproxima até a cidade e mostra o DEC e o FEC dos conjuntos comparados aos limites. No explorador, o cursor passa sobre municípios de várias regiões, abre o painel de Maringá e troca o indicador."></a>

**[Ver demonstração completa (1 min 37 s)](docs/capturas/demo-completa.mp4)** · [versão de celular (38 s)](docs/capturas/demo-celular.mp4) · [como rodar na sua máquina](#como-rodar)

</div>

> **Limitação:** a análise é descritiva. Os números são médias por conjunto elétrico, e não por rua ou bairro, e não indicam a causa das interrupções nem a responsabilidade de ninguém. Veja [todas as limitações](#limitações).

## Verificação dos dados

Os números do site são calculados duas vezes, por dois programas que não compartilham código: o pipeline, em pandas ([`src/caiualuz`](src/caiualuz)), e uma segunda implementação, em SQL no DuckDB ([`verificacao`](verificacao)), que parte dos mesmos arquivos brutos.

| O que foi conferido | Resultado |
|---|---|
| Valores comparados entre as duas implementações | **152.216, com 0 divergências** ([detalhe por bloco](docs/verificacao/comparacao.md)) |
| DEC, FEC e limites contra os arquivos oficiais da ANEEL | sem nenhuma diferença |
| Registros sorteados e conferidos no arquivo bruto | 30 de 30 interrupções e 10 de 10 dias de clima |

A cada push, um teste roda as duas implementações lado a lado sobre uma amostra e falha em qualquer diferença.

**A conclusão depende das escolhas?** No estado, um dia de clima severo tem 3,1 vezes as interrupções não programadas de um dia de tempo bom, comparando cada conjunto elétrico com ele mesmo. As estações do INMET têm falhas, então a conta foi refeita com cortes diferentes de cobertura, a parcela mínima de dias medidos para um ano entrar:

| Cobertura mínima | Pares de município e ano que entram | Clima severo ÷ tempo bom |
|---|---:|---:|
| sem exigência | 2.394 | 3,09 |
| 50% (em uso) | 2.149 | 3,12 |
| 70% | 2.027 | 3,11 |
| 80% | 1.978 | 3,11 |

Com nove combinações de limiares de chuva e de vento, a razão vai de 2,4 a 3,3. A segunda implementação acha erro de programação, e não erro de método: as duas usam as mesmas definições. O [relatório da verificação](docs/verificacao/relatorio-verificacao.md) traz os erros encontrados e corrigidos.

## O problema

Os dados sobre falta de energia existem, mas estão em arquivos com milhões de linhas, em formatos diferentes, que mudam de estrutura de um ano para outro. A ANEEL mede a continuidade por **conjunto elétrico**, e não por município, e o clima está em outra fonte, com estações que passam dias sem medir. Para uma pessoa comum, é impossível responder "como está a minha cidade?".

## A solução

A página inicial conta o Paraná em três passos que acompanham a rolagem. A pessoa escolhe o próprio município, na busca ou com um clique no mapa, e a rolagem passa a contar a história dele; o endereço guarda a escolha, então o link compartilhado já abre no mesmo município. Depois, o mapa fica livre para explorar. Tudo é gerado a partir de arquivos públicos, sem servidor, e as páginas funcionam sem JavaScript.

| Camada | O que faz |
|---|---|
| Pipeline (Python, pandas, DuckDB) | Baixa os arquivos oficiais, limpa os dois formatos de interrupções, liga cada município aos conjuntos que o atendem, separa dias de clima severo e de tempo bom e grava JSON pequenos |
| Site (Astro) | Gera uma página por município, o ranking dos conjuntos e as páginas de metodologia, em HTML pronto |
| Visualização (D3) | Desenha o mapa e os gráficos na construção; no navegador, só liga zoom, busca e painel |
| Movimento (GSAP) | Coreografa a história da página inicial e a entrada dos números e gráficos |
| Automação (GitHub Actions) | Testa tudo a cada push e refaz os dados toda semana |

## Arquitetura

```mermaid
flowchart LR
    A[ANEEL<br/>interrupções, DEC, FEC,<br/>limites, BDGD] --> P[Pipeline em Python<br/>pandas e DuckDB]
    B[INMET<br/>vento e chuva por hora] --> P
    C[IBGE<br/>malha e população] --> P
    P --> J[data/processed<br/>JSON versionados, ODbL]
    J --> S[Astro na construção<br/>D3 desenha mapas e gráficos]
    S --> H[HTML estático<br/>funciona sem JavaScript]
    H --> N[Navegador<br/>D3 liga a interação<br/>GSAP coreografa]
    G[GitHub Actions] -.toda semana.-> P
    G -.a cada push.-> T[Testes, lint,<br/>verificação do site]
```

### Modelo de dados

As entidades principais e como elas se ligam. O modelo completo, com todas as tabelas, está em [docs/dados/modelo.md](docs/dados/modelo.md); veja também o [dicionário](docs/dados/dicionario.md) de cada coluna e o [fluxo](docs/dados/fluxo.md), com a regra de cada junção.

<!-- diagrama gerado: início -->

```mermaid
erDiagram
    DISTRIBUIDORA ||--o{ CONJUNTO : "opera"
    CONJUNTO ||--|{ LIGACAO_CONJUNTO_MUNICIPIO : "atende"
    MUNICIPIO ||--|{ LIGACAO_CONJUNTO_MUNICIPIO : "é atendido por"
    CONJUNTO ||--o{ INTERRUPCAO : "registra"
    MUNICIPIO |o--o{ INTERRUPCAO : "aparece em, desde 2026"
    CONJUNTO ||--|{ INDICADOR_ANUAL : "soma em"
    MUNICIPIO ||--|{ ESTACAO_DO_MUNICIPIO : "consulta"
    ESTACAO ||--o{ ESTACAO_DO_MUNICIPIO : "é consultada em"
    MUNICIPIO }|--|{ DIA_CLASSIFICADO : "usa, pelas suas estações"
    DISTRIBUIDORA {
        texto cnpj PK
    }
    CONJUNTO {
        inteiro codigo_do_conjunto PK
        inteiro cnpj_da_distribuidora FK
    }
    MUNICIPIO {
        texto codigo_ibge PK
    }
    LIGACAO_CONJUNTO_MUNICIPIO {
        inteiro codigo_do_conjunto PK,FK
        texto codigo_ibge_do_municipio PK,FK
    }
    INTERRUPCAO {
        inteiro codigo_do_conjunto FK
        inteiro cnpj_da_distribuidora FK
        texto codigo_ibge_do_municipio FK
    }
    INDICADOR_ANUAL {
        inteiro codigo_do_conjunto PK,FK
        inteiro ano PK
    }
    ESTACAO {
        texto codigo_inmet PK
    }
    ESTACAO_DO_MUNICIPIO {
        texto codigo_ibge PK,FK
        texto codigo_inmet PK,FK
    }
    DIA_CLASSIFICADO {
        texto estacoes_do_municipio PK
        data data PK
        texto codigo_da_estacao FK
    }
```

<!-- diagrama gerado: fim -->

## Decisões técnicas e por quê

Cada decisão tem um registro curto em [docs/adr](docs/adr/).

- **Astro sem JavaScript por padrão** ([ADR 0001](docs/adr/0001-site-estatico-sem-javascript-por-padrao.md)). O público abre no celular, no 4G. As páginas de texto só carregam o botão de tema (1 kB), as de município e o ranking carregam uma entrada animada que nada essencial exige, e a inicial carrega 86 kB comprimidos.
- **D3 para os dados, na construção** ([ADR 0002](docs/adr/0002-d3-desenha-na-construcao.md)). O mapa chega pronto no HTML, cada município é um link. Nada de Leaflet, Mapbox ou chave de API.
- **Dados abertos sem servidor** ([ADR 0003](docs/adr/0003-dados-abertos-sem-servidor.md)). Os JSON ficam no git: o histórico mostra quando cada número mudou.
- **GSAP só para a coreografia, presa à rolagem** ([ADR 0004](docs/adr/0004-gsap-so-para-coreografia.md)). As cenas acompanham a posição da rolagem nos dois sentidos (ScrollTrigger com scrub), com snap suave só perto do centro de cada passo. O mapa nunca perde a cor: as cenas mudam o destaque, o zoom e a cor de cada ano, interpolada sem passar pelo cinza. O mapa fica preso com `position: sticky`, sem sequestrar a rolagem. Com movimento reduzido, cada passo aparece direto no estado final, e uma nota explica por que nada se move, com um botão que liga as animações só naquela visita.
- **Escala Inferno e dois temas** ([ADR 0005](docs/adr/0005-cores-e-temas.md)). Perceptualmente uniforme e legível com daltonismo, do escuro à luz. Página inicial escura para impacto; páginas de leitura claras por padrão, com tema escuro opcional.
- **Tipografia auto-hospedada** ([ADR 0006](docs/adr/0006-tipografia-auto-hospedada.md)). Fraunces e Public Sans servidas pelo próprio site: nenhum IP vai para terceiros.

## Desafios e como foram resolvidos

- **Dias sem medição do INMET.** A estação mais próxima de Toledo ficou 277 dias sem medir chuva e rajada. Esses dias saem da comparação e, neles, vale a próxima estação com as duas medições (até 3, a até 100 km). Em Toledo a reserva quase não ajuda, porque a segunda estação raramente mede rajada: os dias sem dado passam de 277 para 274 ([ADR 0007](docs/adr/0007-clima-com-estacoes-de-reserva.md)).
- **O limiar de "clima severo" é uma escolha.** A comparação foi refeita com nove combinações de chuva e rajada; a conclusão se mantém em todas.
- **Quantas vezes mais?** Somar todos os conjuntos inflava a razão entre dias de clima severo e de tempo bom. O site destaca cada conjunto comparado com ele mesmo e mostra, ao lado, quanto o número muda com outras escolhas ([ADR 0008](docs/adr/0008-razao-do-clima-dentro-de-cada-conjunto.md)).
- **Município não é conjunto.** Cada página de município usa os conjuntos com mais interrupções registradas nele (os arquivos informam o município desde 2026) até somarem 80%.
- **Cinco distribuidoras, dois formatos de arquivo, conjuntos de divisa.** Cada conjunto é identificado pelo CNPJ da distribuidora; conjuntos de divisa entram pelo município paranaense.
- **Desempenho no 4G.** Mapa desenhado na construção, camada de conjuntos sob demanda, um orçamento de 90 kB de JavaScript verificado por teste.
- **Acessibilidade.** Cada município alcançável pelo teclado, com rótulo para leitor de tela; tabela com os mesmos dados do mapa; contraste AA conferido por código; nenhuma informação só por cor ou só por animação.
- **Auditoria dos dados.** As contas foram refeitas a partir dos arquivos brutos: chaves únicas, fusos, DEC e FEC refeitos a partir das interrupções em dois conjuntos (até 1,1% do oficial nos dois; de 2020 a 2024, em 6 a 12 conjuntos por ano a diferença passa de 2%, e por isso o site usa o valor oficial), 20 dias de clima conferidos um a um contra o arquivo bruto. Ela achou a causa lida errado em 81% das interrupções de 2020 e dois meses ausentes nos arquivos; o primeiro foi corrigido, o segundo é declarado no site ([relatório](docs/auditoria-dados.md)).
- **Linguagem.** Todo texto é descritivo: mostra o que os dados registram, com fonte e data, sem atribuir causa ou culpa.

## Números de qualidade

| Item | Resultado |
|---|---|
| Testes do pipeline (pytest) | cobertura mínima de 90%, que reprova a integração contínua; complexidade máxima 8 e funções de até 40 linhas |
| Esquemas das tabelas (Pandera) | 15 tabelas, do bruto ao agregado, validadas em toda execução do pipeline: tipos, chaves únicas, faixas e regras entre colunas ([esquemas](docs/verificacao/esquemas.md)) |
| Testes do site | regras (node --test), site construído, navegador e regressão visual com 10 capturas de referência (celular e computador), com Playwright contra o build de produção |
| Estrutura do código do site (ESLint e jscpd) | complexidade máxima 8, funções de até 40 linhas e no máximo 5 parâmetros, sem exceções; nenhum trecho duplicado |
| Navegadores | Chromium (sem interface e com janela visível) e Firefox, com e sem movimento reduzido |
| Lighthouse CI, a cada push (celular simulado, mediana de três rodadas) | mínimos que reprovam a integração contínua: desempenho 90 e acessibilidade 100 em quatro páginas (início, município, ranking e metodologia). Os relatórios de uma execução que falha ficam guardados na integração contínua |
| JavaScript da página inicial (comprimido) | 86 kB, com orçamento de 90 kB verificado por teste |
| Páginas de leitura | metodologia e fontes só com o botão de tema (1 kB); município e ranking com uma entrada curta de títulos, números e gráficos (GSAP), que termina sempre no valor do dado |
| Links e texto | links internos e âncoras das 405 páginas a cada push; links externos toda madrugada; ortografia em português com cspell; nenhuma palavra grudada em link |
| Acessibilidade (axe-core) | nenhuma violação WCAG 2.2 A e AA em 7 páginas, nos temas claro e escuro, e com o painel do explorador aberto |
| Contraste e daltonismo | [relatório](docs/acessibilidade-das-cores.md) gerado por código |

## Fontes de dados

Todos os números vêm de arquivos públicos e oficiais. Cada gráfico do site mostra a fonte e a data dos dados.

| Dado | Fonte | Endereço |
|------|-------|----------|
| DEC, FEC, limites e compensações | ANEEL, Indicadores coletivos de continuidade | <https://dadosabertos.aneel.gov.br/dataset/indicadores-coletivos-de-continuidade-dec-e-fec> |
| Interrupções | ANEEL, Interrupções de energia elétrica nas redes de distribuição | <https://dadosabertos.aneel.gov.br/dataset/interrupcoes-de-energia-eletrica-nas-redes-de-distribuicao> |
| Municípios de cada conjunto | ANEEL, Indicadores de qualidade por município | <https://dadosabertos.aneel.gov.br/dataset/indqual-municipio> |
| Autos de infração | ANEEL, Autos de infração | <https://dadosabertos.aneel.gov.br/dataset/auto-de-infracao> |
| Vento e chuva por hora | INMET, dados históricos das estações automáticas | <https://portal.inmet.gov.br/dadoshistoricos> |
| População | IBGE, Censo 2022, tabela 4709 | <https://sidra.ibge.gov.br/tabela/4709> |
| Malha dos municípios | IBGE, API de malhas | <https://servicodados.ibge.gov.br/api/docs/malhas?versao=4> |
| Contorno dos conjuntos elétricos | ANEEL, Base de Dados Geográfica da Distribuidora (BDGD) | <https://dadosabertos-aneel.opendata.arcgis.com/> |

Os dados da ANEEL são publicados sob a licença Open Database License (ODbL).

**Clima: Instituto Nacional de Meteorologia (INMET).** As páginas oficiais do
INMET consultadas em 15/12/2026 dizem que os dados são públicos e gratuitos e
não declaram uma licença; o instituto informa que "o uso e aplicação desses
dados é de responsabilidade do usuário" ([página oficial](https://portal.inmet.gov.br/noticias/saiba-como-acessar-os-dados-meteorol%C3%B3gicos-dispon%C3%ADveis-no-site-do-inmet)).
O projeto credita a fonte em cada gráfico; o detalhe está em
[LICENSE-DATA.md](LICENSE-DATA.md#clima-inmet).

O
projeto não usa mapas de falta de energia em tempo real nem faz coleta contínua:
só baixa os arquivos consolidados, uma vez por semana. A malha e a população do
IBGE, que quase não mudam, ficam no repositório
([cópia local, com origem e data](data/referencia/ibge/FONTE.md)).

Os nomes dos arquivos e das colunas usados estão nos módulos de leitura e limpeza, em [src/caiualuz/limpeza](src/caiualuz/limpeza).

## Metodologia

A análise é **descritiva**: mostra o que os dados oficiais registram. O site não afirma o que causou as interrupções nem atribui culpa a ninguém.

- **Distribuidoras.** Todas as que têm concessão no Paraná
  (`config/projeto.toml`). De cada uma entram só os conjuntos elétricos que a
  ANEEL liga a algum município paranaense.
- **Conjuntos e municípios.** A ANEEL apura a continuidade por conjunto
  elétrico, e não por município. Cada município usa os conjuntos com mais
  interrupções registradas nele, do maior para o menor, até somarem 80% das
  interrupções do município (os arquivos informam o município desde 2026). Os
  números são do conjunto inteiro, incluindo a parte em municípios vizinhos.
- **DEC e FEC anuais.** Soma dos valores mensais publicados. Ano com menos de 12
  meses é marcado como incompleto e fica fora do ranking.
- **Ranking.** DEC apurado dividido pelo limite do mesmo ano, no último ano
  completo.
- **Interrupções.** Contam as de 3 minutos ou mais, no dia em que começaram,
  incluindo as programadas e as que a regulação exclui do DEC e do FEC. O tempo
  de restabelecimento é a mediana da duração das não programadas.
- **Clima.** Estações automáticas do INMET, com as horas convertidas de UTC para
  o horário de Brasília. Em cada dia vale a estação mais próxima do município
  que tenha medido chuva e rajada em ao menos 18 horas (até 3 estações, a até
  100 km). Dia de
  clima severo: rajada de 60 km/h ou mais, ou chuva de 50 mm ou mais. Dia em que
  nenhuma estação mediu fica "sem dado meteorológico", fora das duas categorias.
  Os limiares são escolhas do projeto e ficam em `config/projeto.toml`; a
  análise de sensibilidade refaz a conta com 30, 40 e 50 mm e 50, 60 e 70 km/h.
- **Mapa.** Seis faixas de cor com aproximadamente o mesmo número de municípios,
  iguais em todos os anos. A camada por conjunto elétrico usa o contorno da
  BDGD.
- **Compensações.** Soma de todos os tipos publicados (mês, trimestre, ano, dia
  crítico e situação de emergência), conforme a lista de siglas da ANEEL.

A página "Metodologia e fontes" do site traz a mesma explicação para o leitor.

Os dois limiares de clima severo foram testados com outros valores (chuva de 30, 40 e 50 mm; rajada de 50, 60 e 70 km/h). A tabela com as nove combinações está na página de metodologia do site.

Para rodar o pipeline e conferir os números na sua máquina, veja o [guia de desenvolvimento](docs/DESENVOLVIMENTO.md).

## Limitações

- Indicadores são médias por conjunto; uma rua ou um bairro pode ter situação
  bem diferente.
- A estação meteorológica pode ficar a dezenas de quilômetros do município, e
  as estações têm períodos sem medição. A página de cada município mostra as
  estações usadas e a distância.
- O mapa por município é uma aproximação: municípios que dividem os mesmos
  conjuntos aparecem com valores iguais.
- Os limiares de clima severo não são uma definição oficial.
- A análise de sensibilidade varia só os limiares de chuva e de rajada; não
  varia o mínimo de horas medidas nem a distância das estações.
- Ficam fora do recorte outras distribuidoras com conjuntos no Paraná (CELESC,
  CERAL-DIS e CASTRO-DIS, nas siglas da ANEEL). O arquivo de 2026 traz códigos de
  município que não batem com a área atendida; os detalhes estão na metodologia
  do site.
- Os arquivos de interrupções anteriores a 2026 não informam o município; por
  isso a análise é feita por conjunto, e a ligação entre município e conjunto
  usa só as interrupções de 2026 em diante.
- Os dados do ano corrente são parciais e podem ser revisados.
- O arquivo de interrupções de 2025 não traz junho da Copel Distribuição, e o de 2022 não
  traz agosto da COCEL. Os totais desses anos não incluem esses meses; o site
  avisa ao lado de cada total. O DEC e o FEC vêm de outro arquivo, completo.
- O arquivo de 2026 mudou de formato e de forma de registrar: um mesmo evento pode
  aparecer uma vez por município atingido. A quantidade de registros não é
  comparável à dos anos anteriores, e 2026 fica fora das comparações entre anos.
- Um ano em que as estações mediram menos de 50% dos dias fica "sem dado" em tudo
  que depende do tempo naquele município.
- A página de cada município usa os conjuntos de hoje. Em 66 municípios há
  conjuntos que só aparecem nos dados a partir de 2022. Em 39
  deles, todos os conjuntos são novos; os anos anteriores vêm dos conjuntos
  extintos que a ligação oficial da ANEEL associa ao município, e a página
  avisa quais são. Nos demais, os anos anteriores não incluem os conjuntos
  novos.
- As interrupções de conjuntos que não são principais nem antecessores de
  nenhum município entram nos totais do estado, mas em nenhuma página: 6,5% em
  2020, 6,1% em 2021 e cerca de 2% de 2022 em diante (tabela na metodologia).
- Alguns registros de interrupção têm duração de semanas ou meses e são
  mantidos como publicados.
- Os números são calculados por um programa a partir dos arquivos publicados e podem conter erros. Em caso de divergência, vale a fonte original.

## Como rodar

O site não é publicado: ele roda na sua máquina, a partir dos dados que já
estão no repositório. Requisitos: Node.js 22 (versão em `.nvmrc`).

```bash
git clone https://github.com/jeanmira/caiualuz.git
cd caiualuz/site
npm ci
npm run build      # gera as 405 páginas em site/dist
npm run preview    # abre em http://localhost:4321
```

Para refazer os dados, rodar os testes do pipeline e regravar a demonstração,
veja o [guia de desenvolvimento](docs/DESENVOLVIMENTO.md). As três gravações
(`demo-completa.mp4`, `demo-readme.gif` e `demo-celular.mp4`) saem do build de
produção com um único comando, a partir de `site/`:

```bash
npm run build && FFMPEG=/caminho/do/ffmpeg npm run demonstracao
```

## Como contribuir

Correções e ideias são bem-vindas. O [guia de contribuição](CONTRIBUTING.md) explica o fluxo, os testes e a linguagem dos textos. Achou um número errado? Abra uma [issue de erro nos dados](https://github.com/jeanmira/caiualuz/issues/new/choose), com a fonte oficial.

## Ideias para quem quiser continuar

- **Relatório por município.** Gerar um relatório para imprimir de cada município fica como extensão possível para quem usar o código, sob responsabilidade de quem gerar.

## Licença

- **Código:** livre para uso não comercial, sob a [PolyForm Noncommercial 1.0.0](LICENSE.md). Para uso comercial, fale com o autor pelo [GitHub](https://github.com/jeanmira).
- **Dados derivados da ANEEL** (`data/processed/` e os arquivos de dados do site): [ODbL 1.0](LICENSE-DATA.md), com crédito à ANEEL. Cada gráfico traz o aviso "Contém dados da ANEEL, disponibilizados sob a licença ODbL 1.0".

Projeto independente, sem vínculo com a ANEEL, o INMET, o IBGE ou qualquer distribuidora de energia.

## Autor

**Jean Marcelo Mira Junior**, engenheiro mecatrônico, trabalha com testes automatizados e IA.

[![GitHub](https://img.shields.io/badge/GitHub-jeanmira-181717?logo=github)](https://github.com/jeanmira)

<div align="center">

Se o projeto foi útil, deixe uma estrela no repositório.

</div>
