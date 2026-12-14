<div align="center">

# Caiu a Luz

**As quedas de energia do Paraná em dados públicos.**

<a href="https://github.com/jeanmira/caiualuz"><img src="docs/capturas/demo-readme.gif" width="960" alt="Demonstração do site: o nome Caiu a Luz acende letra por letra sobre fundo escuro; um contador sobe até 3.458.029 interrupções; o mapa do Paraná mostra os 35 conjuntos elétricos acima do limite de DEC, aproxima até Toledo com os números dos seus conjuntos e pinta os municípios ano a ano; no mapa livre, a busca por Toledo abre o painel do município; por fim, a página de Toledo com os gráficos se desenhando."></a>

[![Integração contínua](https://github.com/jeanmira/caiualuz/actions/workflows/integracao-continua.yml/badge.svg)](https://github.com/jeanmira/caiualuz/actions/workflows/integracao-continua.yml)
[![Licença do código: PolyForm Noncommercial](https://img.shields.io/badge/c%C3%B3digo-PolyForm%20Noncommercial%201.0.0-orange)](LICENSE.md)
[![Licença dos dados: ODbL](https://img.shields.io/badge/dados-ODbL%201.0-2ea44f)](LICENSE-DATA.md)
[![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Astro](https://img.shields.io/badge/Astro-7-BC52EE?logo=astro&logoColor=white)](https://astro.build/)
[![D3](https://img.shields.io/badge/D3-mapas%20e%20gr%C3%A1ficos-F9A03C?logo=d3dotjs&logoColor=white)](https://d3js.org/)
[![GSAP](https://img.shields.io/badge/GSAP-coreografia-0AE448)](https://gsap.com/)

O site ainda não está publicado. Vídeos: [computador, 1920 x 1080](docs/capturas/demo-linkedin.mp4) · [celular](docs/capturas/demo-celular.mp4).

</div>

---

## Em 30 segundos

Um site que mostra, para cada um dos 399 municípios do Paraná, quantas vezes e por quanto tempo falta energia, com dados oficiais da ANEEL, do INMET e do IBGE. A página inicial conta a história em rolagem, de todo o estado até Toledo; depois, o mapa fica livre para explorar. Tudo é gerado a partir de arquivos públicos, sem servidor, e funciona sem JavaScript.

## O problema

Os dados sobre falta de energia existem, mas estão em arquivos com milhões de linhas, em formatos diferentes, que mudam de estrutura de um ano para outro. A ANEEL mede a continuidade por **conjunto elétrico**, e não por município, e o clima está em outra fonte, com estações que passam dias sem medir. Para uma pessoa comum, é impossível responder "como está a minha cidade?".

## A solução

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

## Decisões técnicas e por quê

Cada decisão tem um registro curto em [docs/adr](docs/adr/).

- **Astro sem JavaScript por padrão** ([ADR 0001](docs/adr/0001-site-estatico-sem-javascript-por-padrao.md)). O público abre no celular, no 4G. As páginas de leitura não carregam JavaScript; a inicial carrega 77 kB comprimidos.
- **D3 para os dados, na construção** ([ADR 0002](docs/adr/0002-d3-desenha-na-construcao.md)). O mapa chega pronto no HTML, cada município é um link. Nada de Leaflet, Mapbox ou chave de API.
- **Dados abertos sem servidor** ([ADR 0003](docs/adr/0003-dados-abertos-sem-servidor.md)). Os JSON ficam no git: o histórico mostra quando cada número mudou.
- **GSAP só para a coreografia** ([ADR 0004](docs/adr/0004-gsap-so-para-coreografia.md)). Cada passo da história é uma função que leva o mapa a um estado completo, nos dois sentidos da rolagem. O mapa fica preso com `position: sticky`, sem sequestrar a rolagem. Com movimento reduzido, nada se move.
- **Escala Inferno e dois temas** ([ADR 0005](docs/adr/0005-cores-e-temas.md)). Perceptualmente uniforme e legível com daltonismo, do escuro à luz. Página inicial escura para impacto; páginas de leitura claras por padrão, com tema escuro opcional.
- **Tipografia auto-hospedada** ([ADR 0006](docs/adr/0006-tipografia-auto-hospedada.md)). Fraunces e Public Sans servidas pelo próprio site: nenhum IP vai para terceiros.

## Desafios e como foram resolvidos

- **Dias sem medição do INMET.** A estação mais próxima de Toledo ficou 213 dias sem medir. Esses dias saem da comparação e, neles, vale a próxima estação com medição (até 3, a até 100 km). Em Toledo, os dias sem dado caíram para 30 ([ADR 0007](docs/adr/0007-clima-com-estacoes-de-reserva.md)).
- **O limiar de "clima severo" é uma escolha.** A comparação foi refeita com nove combinações de chuva e rajada; a conclusão se mantém em todas.
- **Município não é conjunto.** Cada página de município usa os conjuntos com mais interrupções registradas nele (os arquivos informam o município desde 2026) até somarem 80%.
- **Cinco distribuidoras, dois formatos de arquivo, conjuntos de divisa.** Cada conjunto é identificado pelo CNPJ da distribuidora; conjuntos de divisa entram pelo município paranaense.
- **Desempenho no 4G.** Mapa desenhado na construção, camada de conjuntos sob demanda, um orçamento de 90 kB de JavaScript verificado por teste.
- **Acessibilidade.** Cada município alcançável pelo teclado, com rótulo para leitor de tela; tabela com os mesmos dados do mapa; contraste AA conferido por código; nenhuma informação só por cor ou só por animação.
- **Revisão jurídica.** Linguagem descritiva, sem atribuir causa ou culpa; licenças de cada fonte; política de correções com registro público; sem dados pessoais ([LEGAL_REVIEW.md](LEGAL_REVIEW.md)).

## Números de qualidade

| Item | Resultado |
|---|---|
| Testes do pipeline (pytest) | 203, cobertura de 97% |
| Testes do site | 38 de regras (node --test) e 35 do site construído e no navegador (Playwright) |
| Lighthouse, página inicial, celular simulado | desempenho 96, acessibilidade 100, boas práticas 100, SEO 100 |
| Lighthouse, página inicial, computador | 100 em tudo |
| JavaScript da página inicial (comprimido) | 77 kB, com orçamento de 90 kB verificado por teste |
| Páginas de leitura | sem JavaScript, além de 1 kB do botão de tema |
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

Os dados da ANEEL são publicados sob a licença Open Database License (ODbL). O
projeto não usa mapas de falta de energia em tempo real nem faz coleta contínua:
só baixa os arquivos consolidados, uma vez por semana.

Os nomes dos arquivos e das colunas usados estão em [PLAN.md](PLAN.md).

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
  que tenha medido ao menos 18 horas (até 3 estações, a até 100 km). Dia de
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
- Os arquivos de interrupções anteriores a 2026 não informam o município; por
  isso a análise é feita por conjunto, e a ligação entre município e conjunto
  usa só as interrupções de 2026 em diante.
- Os dados do ano corrente são parciais e podem ser revisados.
- Alguns registros de interrupção têm duração de semanas ou meses e são
  mantidos como publicados.
- A licença de uso dos dados históricos do INMET não está explícita no portal e
  precisa ser confirmada antes da publicação.
- Os números são calculados por um programa a partir dos arquivos publicados e podem conter erros. Em caso de divergência, vale a fonte original.

## Desenvolvimento

Instalação, testes e atualização dos dados: [docs/DESENVOLVIMENTO.md](docs/DESENVOLVIMENTO.md).

Para regravar a demonstração (GIF e vídeos de `docs/capturas`) com um único comando, a partir de `site/`, depois de construir o site:

```bash
npm run build && FFMPEG=/caminho/do/ffmpeg npm run demonstracao
```

## Licença

O código está sob a **[PolyForm Noncommercial License 1.0.0](LICENSE.md)**.

**Código e dados têm licenças diferentes:**

| O quê | Licença |
|---|---|
| Código deste repositório | [PolyForm Noncommercial 1.0.0](LICENSE.md): uso não comercial livre; uso comercial do código exige licença paga |
| Dados derivados da ANEEL (`data/processed/` e os arquivos de dados servidos pelo site) | [ODbL 1.0](LICENSE-DATA.md): uso livre, **inclusive comercial**, com crédito à fonte e mantendo a mesma licença em bases derivadas |

Páginas, mapas e gráficos são obras produzidas com esses dados e trazem o aviso: "Contém dados da ANEEL, disponibilizados sob a licença ODbL 1.0."

Os conjuntos de dados da ANEEL usados estão sob a ODbL no portal da agência. A BDGD da ANEEL, o INMET e o IBGE não declaram licença e são usados com crédito à fonte, pela regra geral de livre utilização dos dados do Poder Executivo federal (Decreto nº 8.777/2016, arts. 3º, IV, e 4º). O INMET informa que "o uso e aplicação desses dados é de responsabilidade do usuário" ([fonte](https://portal.inmet.gov.br/noticias/saiba-como-acessar-os-dados-meteorol%C3%B3gicos-dispon%C3%ADveis-no-site-do-inmet)). Detalhes em [LICENSE-DATA.md](LICENSE-DATA.md).

## Licença comercial

O código é **livre** para uso pessoal, estudo, pesquisa, ensino, imprensa e organizações sem fins lucrativos, nos termos da [PolyForm Noncommercial 1.0.0](LICENSE.md).

Para **uso comercial** do código (por exemplo, em produto ou serviço de uma empresa), a licença é negociada diretamente com o autor. Contato: abra uma [issue](https://github.com/jeanmira/caiualuz/issues) com o título "Licença comercial" ou fale pelo [perfil no GitHub](https://github.com/jeanmira). A licença comercial cobre só o código; os dados derivados da ANEEL continuam sob a [ODbL 1.0](LICENSE-DATA.md), que já permite uso comercial.

## Aviso legal

- **Independente e não oficial.** Projeto de uma pessoa física, sem vínculo com a ANEEL, o INMET, o IBGE nem com qualquer distribuidora de energia ou empresa do seu grupo.
- **Uso nominativo das marcas.** Os nomes das distribuidoras aparecem só para identificar a quem os dados oficiais se referem, sem logotipos, cores ou qualquer conotação comercial. Cada distribuidora é identificada pelo CNPJ que consta nos arquivos da ANEEL.
- **Conteúdo descritivo.** O site mostra o que os dados públicos registram. Não afirma a causa de nenhuma interrupção nem a responsabilidade de ninguém, e não é laudo técnico, perícia, parecer jurídico nem documento oficial.
- **Erros e correções.** Os números são calculados por um programa e podem conter erros; em caso de divergência, vale a fonte original. Pedidos de correção e manifestações de empresas e órgãos citados vão por [issue](https://github.com/jeanmira/caiualuz/issues), com primeira resposta em até 10 dias úteis; as correções ficam registradas com data na página "Correções e manifestações" do site.
- **Privacidade.** O site não coleta dados pessoais: não há cadastro, cookies, rastreadores nem recursos de terceiros.

## Autor

**Jean Marcelo Mira Junior**, engenheiro mecatrônico, trabalha com testes automatizados e IA.

[![GitHub](https://img.shields.io/badge/GitHub-jeanmira-181717?logo=github)](https://github.com/jeanmira)

<div align="center">

Se o projeto foi útil, deixe uma estrela no repositório.

</div>
