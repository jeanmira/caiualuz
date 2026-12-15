# Relatório da verificação dos dados

Verificação feita em 14/12/2026, com padrão de prova: o objetivo foi achar o
erro, e não confirmar o resultado. Três revisores trabalharam em separado, e
nenhum deles escreveu o pipeline:

- um **perito** escreveu uma segunda implementação, independente, em SQL no
  DuckDB, a partir do texto da metodologia, sem usar nenhuma função do
  pipeline;
- um **revisor** contestou o trabalho do perito, conferindo cada afirmação;
- um terceiro revisor fez o **registro de afirmações** e a revisão de
  linguagem, com o cuidado de um revisor jurídico.

Período dos dados: interrupções de 01/01/2020 a 30/09/2026; comparação com o
clima de 01/01/2020 a 31/12/2025.

**O que esta verificação não prova.** A segunda implementação usa as mesmas
definições do pipeline (unidade contada, limiares, escolha dos conjuntos e das
estações). Ela acha erro de programação, e não erro de método: os problemas de
método corrigidos em 15/12/2026 passaram por ela sem nenhuma divergência.

## O que foi checado e como

| Frente | Método | Onde está |
|---|---|---|
| Linhagem das fontes | Endereço, data do download, tamanho e SHA-256 de cada arquivo bruto; linhas em cada etapa (bruto, limpo, sem duplicatas, recorte, agregado), com o motivo de cada redução | `fontes.md`, `linhagem.md` |
| Segunda implementação | Recálculo a partir dos brutos de tudo o que o site publica: série do estado, DEC, FEC e limites, ranking, conjuntos acima do limite, e o clima das 399 páginas (resumo, por ano, sensibilidade, dias sem dado, dias com mais interrupções, estações) | pasta `verificacao/`, `comparacao.md` |
| Números oficiais | DEC, FEC e limites de cada conjunto contra os indicadores publicados pela ANEEL | `comparacao.md` |
| Amostras | 30 interrupções e 10 dias do INMET sorteados (semente 20261214), conferidos no arquivo bruto com outro leitor | `amostras.md` |
| Esquemas | Pandera em 12 tabelas, do bruto ao agregado, em toda execução do pipeline | `esquemas.md` |
| Afirmações | 223 frases do site, do README e dos documentos com número, comparação ou conclusão | `afirmacoes.md` |

**Critério de comparação:** inteiros iguais; números reais com diferença de
no máximo 0,0001, que é a precisão gravada pelos dois lados.

## Resultados

- **As duas implementações batem em 152.216 valores, com 0 divergências**, nos
  dados reais e na pasta de amostra. Na integração contínua, um teste roda o
  pipeline e a segunda implementação lado a lado sobre a amostra e falha em
  qualquer diferença.
- **DEC, FEC e limites** são a soma dos valores mensais oficiais e batem com os
  arquivos da ANEEL, sem nenhuma diferença.
- **Amostras:** 30 de 30 interrupções e 10 de 10 dias do INMET conferem com o
  arquivo bruto.
- **Remoções da limpeza:** o arquivo de 2025 vem inteiro em dobro (702.682
  linhas removidas, todas cópias exatas); o corte de 3 minutos e os filtros de
  distribuidora fazem o que o texto diz. Nenhum dado válido foi removido.

Números atualizados em 15/12/2026, depois de retirar da comparação os dias dos
meses que faltam no arquivo, de adotar a razão dentro de cada conjunto
([ADR 0008](../adr/0008-razao-do-clima-dentro-de-cada-conjunto.md)) e de exigir que as
estações tenham medido ao menos 50% dos dias de cada ano
([ADR 0009](../adr/0009-cobertura-minima-das-estacoes.md)). Com os limiares em uso (50 mm de chuva ou 60 km/h de rajada):

| | Razão: interrupções por dia em clima severo ÷ em tempo bom | % das interrupções não programadas que começaram em tempo bom |
|---|---|---|
| Toledo (121 dias de clima severo, 1.767 de tempo bom, 274 sem dado) | 3,69 | 79,9% |
| Estado (194 conjuntos), tudo somado | 3,42 | 88,4% |
| Estado, cada conjunto comparado com ele mesmo (o número que o site destaca) | 3,12 | — |
| Estado, cada conjunto com ele mesmo, nas 9 combinações de limiares | de 2,4 a 3,3 | de 77% a 92% |

Em todas as combinações, um dia de clima severo tem mais interrupções do que
um dia de tempo bom, e a maior parte das interrupções começa em dias de tempo
bom. A comparação é descritiva e não indica a causa das interrupções.

## Diferenças encontradas e correções

Cada correção foi um commit, com teste, e com `data/processed` reprocessado.
Os valores antigo e novo dos números que mudaram estão nas colunas abaixo e nos
registros de decisão 0007, 0008 e 0009.

| # | Problema | Como foi achado | Correção | Efeito principal |
|---|---|---|---|---|
| 1 | A sensibilidade escolhia a estação de cada dia com os limiares em uso, e não com os do cenário | Divergência entre as implementações | Cada cenário recombina as estações com os próprios limiares (de80d86) | Linha em uso igual; as outras oito mudam |
| 2 | 29 conjuntos criados em 2022 contavam 2020 e 2021 como dias sem interrupção | Perito | Cada conjunto conta a partir do primeiro mês com DEC publicado (c137591) | Razão do estado 3,4565 → 3,4339 |
| 3 | A hora do INMET era atribuída ao início, e não ao fim | Perito e revisor | Hora anterior, declarada como suposição (fadaa41) | Toledo 3,7287 → 3,7159 |
| 4 | Só estações do Paraná, embora o método ordene pela distância | Perito | Entram SC, SP e MS (67125fd) | 121 municípios mudam a lista; 36 têm a mais próxima em outro estado |
| 5 | Conjuntos extintos fora de qualquer página e da análise do estado | Perito e revisor | Atribuídos pela ligação oficial da ANEEL (4c115f1) | Fora das páginas em 2020: 15,8% → 6,5% |
| 6 | O mesmo valor podia sair com arredondamentos diferentes; 3,74 escrito no lugar de 3,73 | Registro de afirmações | Regra única de arredondamento, com teste (9d3dea6) | — |
| 7 | A soma da chuva em ponto flutuante deixava 30,0 mm como 29,999999999999996 | Segunda implementação | Chuva do dia arredondada a 0,1 mm (f98839e) | Cenário 30 mm/70 km/h de cinco páginas |
| 8 | Um conjunto era dado como extinto quando o arquivo da distribuidora acabava | Segunda implementação, na amostra | Extinto só quem para antes da distribuidora (640f515) | Nenhum número de hoje; protege as atualizações |
| 9 | Os dias usados de cada estação contavam até 2026 numa seção sobre 2020 a 2025 | Registro de afirmações | Dias recortados no período da comparação (4d39dd9) | Toledo, A820: 2.189 → 1.916 dias |

O registro também achou textos com números desatualizados ou sem fonte no
README, nos registros de decisão, na auditoria anterior e no site. Foram
corrigidos ou retirados (65583ef e 5f8105c), e o tamanho do JavaScript da
página inicial passou a ser conferido por teste.

## Hora do INMET: a suposição declarada

A documentação do INMET diz que os horários estão em UTC e que as medidas das
estações automáticas são integralizadas no período de uma hora. Ela não diz,
para a chuva e a rajada, se a linha das 12h UTC vale para a hora que começa
ou para a que termina nesse horário. O site adota a hora anterior, que é a
mesma convenção das máximas e mínimas de temperatura do INMET.

O revisor conferiu essa escolha nos próprios arquivos das estações do Paraná,
de 2020 a 2025, comparando a linha em que a chuva começa com a linha anterior
e com a seguinte:

| Teste | Da linha anterior para a linha do evento | Da linha do evento para a seguinte |
|---|---:|---:|
| Início de chuva (2.122 linhas com 5 mm ou mais, depois de uma hora seca): temperatura | −3,46 °C | +0,34 °C |
| Início de chuva: umidade | +14,9 pontos | −0,86 ponto |
| Rajadas de 17 m/s ou mais (1.460 linhas): temperatura | −2,92 °C | −0,02 °C |

A queda de temperatura e a alta de umidade acontecem na própria linha do
evento, o que é compatível com a medição da hora que termina nela.

## O que continua fora da verificação

- Os endereços finais dos arquivos da ANEEL não são registrados pelo
  pipeline; a linhagem registra o conjunto de dados e o nome do recurso. Não
  houve acesso à internet para conferir se as cópias locais ainda batem com o
  servidor.
- Compensações, autos de infração, população e contornos (BDGD e malha do
  IBGE) não foram recalculados.
- A distribuição por faixa de duração e por causa não foi comparada.
- 49 interrupções de 2026 da Copel Distribuição vêm com código de conjunto 0
  e saem de todas as contagens (35 delas com 3 minutos ou mais, 0,007% do
  ano).
- O DEC refeito a partir das interrupções difere do oficial em mais de 2% em 6
  a 12 conjuntos por ano de 2020 a 2024. Esse número não é publicado: o site
  usa o DEC oficial.

## Decisões da revisão de linguagem

- **"Tempo bom".** O revisor sugeriu trocar o nome por "dias sem clima severo
  registrado". O nome foi mantido: ele é definido em cada seção em que aparece
  (dia com medição e sem chuva de 50 mm nem rajada de 60 km/h), e o nome longo
  prejudicaria a leitura dos gráficos.
- **Avisos acrescentados em 15/12/2026**, cada um com teste no site construído
  ou no navegador; nenhum número mudou:
  - o mês que falta no arquivo (junho de 2025, Copel Distribuição) é dito
    também junto aos gráficos de duração e de causa da página do município;
  - na tabela de clima por ano e no indicador "Quedas em tempo bom" do mapa,
    2026 aparece como "fora da análise de clima";
  - o INMET está nas fontes da história da página inicial;
  - a parcela das interrupções de cada conjunto diz "desde 2026" também na
    história do município;
  - a quantidade de conjuntos de cada distribuidora vem com o período ("178
    conjuntos com dados entre 2020 e 2026");
  - o aviso de que os tipos de compensação mudam entre os anos está junto ao
    gráfico da página inicial e às tabelas das páginas dos municípios.
