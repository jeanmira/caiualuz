# Auditoria dos dados e da análise

Esta revisão foi feita com ceticismo, para achar erros. Um auditor que não
escreveu o pipeline refez as contas a partir dos arquivos brutos em
`data/raw`, com scripts próprios em DuckDB e Python. Ele não usou as funções do
projeto, exceto para comparar resultados. Depois cada problema crítico foi
conferido de novo antes de qualquer correção. Data da auditoria: 14/12/2026.
Período dos dados: 01/01/2020 a 30/09/2026.

> Os números deste relatório são os da manhã de 14/12/2026. A verificação
> feita na tarde do mesmo dia (`docs/verificacao/relatorio-verificacao.md`)
> corrigiu oito pontos do pipeline e mudou vários deles; os valores atuais e
> a história de cada mudança estão lá e em `docs/adr` (hoje, no estado, a razão
> destacada é 3,1, comparando cada conjunto com ele mesmo). Aqui foram
> corrigidos só os erros que este texto já tinha quando foi escrito.

## Resumo

| Gravidade | Problema | Situação |
|---|---|---|
| Crítica | Junho de 2025 da Copel e agosto de 2022 da COCEL não estão nos arquivos de interrupções da ANEEL | Lacuna declarada no site e em `distribuidoras.json`; totais não estimados |
| Crítica | Causa da interrupção lida com um separador só: 81% de 2020 e 7% de 2025 viravam "Não classificada" | Corrigido e reprocessado |
| Alta | Percentual em tempo bom com dois denominadores (página do município × história e mapa) | Corrigido: uma função só |
| Alta | 2026 entra nas análises de clima que juntam anos, apesar do formato novo | Corrigido: o clima cobre 2020 a 2025 |
| Alta | Conjuntos criados em 2022 deixam 59 municípios com 2020–2021 vazios ou truncados, sem aviso | Declarado: 66 páginas avisam quais conjuntos começam depois de 2020 |
| Média | Dia sem nenhuma medição de rajada (ou de chuva) pode ser classificado como tempo bom | Corrigido: a hora só conta com as duas medições |
| Média | Códigos IBGE errados no arquivo de 2026 (homônimos de SC, municípios de SP e MG) e pares conjunto–município fora da ligação da ANEEL | Declarado na metodologia; códigos usados como publicados |
| Média | "Todas as distribuidoras com concessão" deixa de fora CELESC, CERAL e CASTRO-DIS, com conjuntos no Paraná | Texto corrigido: recorte de cinco distribuidoras declarado |
| Baixa | 218 interrupções de 2026 com mais de 30 dias, uma terminando em 2031 | Declarado na metodologia; mantidos como publicados (a mediana não muda) |

## 1. Duplicidade e chaves únicas

**Como.** Contagem de linhas brutas, de linhas distintas e de cada chave
candidata, por arquivo e entre arquivos.

**Resultado.**
- O arquivo de 2025 traz todas as linhas em dobro (1.405.278 linhas brutas nos
  conjuntos do Paraná, 702.596 distintas). Os outros anos têm de 23 a 606 linhas
  repetidas. O pipeline remove as linhas idênticas comparando todas as colunas
  padronizadas, e o resultado é o mesmo que comparando todas as colunas do
  arquivo.
- Nenhuma interrupção aparece em dois arquivos anuais. A que começa em 31/12 e
  termina em 1/1 fica só no arquivo do ano de início.
- Linhas quase idênticas (mesmo conjunto, início e fim, códigos diferentes)
  somam uns 5% por ano. Quase todas têm unidades consumidoras atingidas
  diferentes, o que indica equipamentos distintos no mesmo evento. O pipeline
  conta as duas. (Até 15/12/2026 este texto dizia que a metodologia declarava
  isso; ela só passou a declarar nessa data.)
- Indicadores (DEC, FEC e consumidores), limites e compensações vêm repetidos
  cerca de duas vezes, sem nenhum valor divergente entre as cópias.
- Ligação município–conjunto e INMET (estação, data e hora) sem chave repetida.

**Testes que travam a regra.** `tests/test_dados_processados.py` confere, nos
dados publicados, que cada município, conjunto, ano das séries, auto de infração
e par município–conjunto aparece uma vez só.

## 2. Datas e horários

**Como.** Busca de início depois do fim, fim ausente, duração zero, durações
acima de 30 dias, datas fora do ano do arquivo e meses vazios por distribuidora.
O fuso foi conferido pelo código e pelo perfil das horas de início.

**Resultado.**
- Nenhum início depois do fim, nenhum fim ausente, nenhuma data ilegível.
- **Fuso.** A ANEEL publica em horário local: as interrupções programadas têm
  pico às 9h–10h, queda ao meio-dia e novo pico às 13h, um expediente. O INMET
  publica em UTC, e o pipeline converte para `America/Sao_Paulo` antes de
  agrupar por dia civil. O cruzamento usa o mesmo fuso e o mesmo dia.
- **Meses faltando.** O arquivo de 2025 não tem nenhuma linha da Copel em junho
  (maio tem 50.987 interrupções e julho 50.695). O de 2022 não tem agosto da
  COCEL. As outras distribuidoras têm esses meses normais.
- Em 2026 há 218 interrupções com mais de 30 dias, quase todas com 1 unidade
  consumidora. A mediana de restabelecimento não muda.

**Correção.** O pipeline lista os meses sem nenhuma interrupção de cada
distribuidora (`listar_meses_sem_interrupcoes`, campo
`meses_sem_interrupcoes_no_arquivo`). O site mostra o aviso ao lado do total da
página inicial e do gráfico anual de cada município atendido pela distribuidora.
O total não é completado com estimativa: o número exibido continua sendo o que
os arquivos trazem.

**Consequência declarada.** Pela média de maio e julho, faltam cerca de 37 a
39 mil interrupções da Copel em 2025. Com elas, 2025 seria o ano com mais
interrupções de 2020–2025. O DEC, o FEC, o ranking e os 35 conjuntos acima do
limite não são afetados, porque vêm do arquivo de indicadores, que tem junho.

**Testes.** `tests/test_metricas.py` (mês vazio de uma distribuidora inteira,
ano parcial até o último dia) e `site/tests/site_construido.test.ts` (aviso na
página inicial e na de Toledo).

## 3. 2026 com 9 meses acima de 2025 inteiro

**Como.** Comparação mês a mês e com os indicadores oficiais, que não mudaram
de formato.

**Resultado.** As quantidades dos dois formatos não são comparáveis. Na área de
concessão da Copel Distribuição (fonte: ANEEL, arquivos de interrupções e de
indicadores coletivos de continuidade):
- de janeiro a setembro, sem junho, a quantidade de registros é 37% maior em
  2026 que em 2025, e os consumidores interrompidos pelo FEC oficial (FEC vezes
  consumidores, somado) são 12% menos (17,3 e 15,2 milhões);
- até 2025, a soma de unidades consumidoras atingidas reproduz o oficial com
  erro de 0% a 4%; em 2026 passa dele em 9% a 27% de janeiro a julho;
- cerca de 10% das linhas de 2026 repetem o mesmo evento em outro município,
  com outro código; agrupando por evento, janeiro a março ficam iguais a 2025;
- a partir de abril, a mediana de unidades consumidoras por interrupção cai
  para 1 e as interrupções de 3 a 10 minutos dobram.

**Correção.** O site já separava 2026 nas contagens com o aviso "formato novo
da ANEEL, não comparável aos anteriores". Agora as análises de clima que juntam
anos (resumo do período, sensibilidade e dias com mais interrupções) também
param em 31/12/2025, com aviso nas páginas. Em Toledo, a razão entre dias de
clima severo e de tempo bom foi de 3,53 para 3,61; no estado, a faixa da
sensibilidade foi de 2,6–3,6 para 2,6–3,7 vezes. O resumo por ano continua mostrando 2026, separado.
Testes: `tests/test_pipeline.py` e `site/tests/site_construido.test.ts`.

## 4. Cruzamento com o tempo

**Como.** O auditor reescreveu a leitura dos CSV do INMET e a classificação do
dia do zero e comparou com o pipeline em Toledo (estações A820 e A825).

**Resultado.**
- 20 dias sorteados (semente 42): 20 de 20 iguais no tipo de dia, na estação, na
  chuva e na rajada. No período inteiro (2.465 dias), nenhuma discordância.
- Totais: 141 dias de clima severo, 2.294 de tempo bom e 30 sem dado; só com a
  A820, 213 dias sem dado (172 em 2024), todos com menos de 18 horas medidas.
- Distâncias: A820 a 30,8 km e A825 a 93,9 km do centro do município.
- Só com a estação mais próxima a conclusão se mantém: razão de 3,59 contra
  3,53, e 81% contra 82% das interrupções em tempo bom (conferência feita com o
  período até 30/09/2026, antes do recorte do item 3).
- **Problema corrigido.** Nos dias em que a A825 substituía a A820, 180 de 183
  eram "tempo bom" sem nenhuma medição de rajada: um dia sem anemômetro só
  poderia ser severo pela chuva. Agora uma hora só conta como medida se a
  estação registrou chuva e rajada; um registro severo de um sensor só continua
  valendo. Em Toledo (2020–2025), os dias sem dado foram de 30 para 274 (a A825
  quase nunca serve de reserva), os dias de clima severo ficaram em 123, a
  razão entre clima severo e tempo bom foi de 3,61 para 3,73 (3,7287; este
  parágrafo dizia 3,74 até a verificação de 14/12/2026, que achou a diferença)
  e o percentual em tempo bom de 82,1% para 79,6%. Correções posteriores da
  verificação mudaram esses números de novo (veja
  `docs/verificacao/relatorio-verificacao.md`). No estado, a razão foi de 3,41 para 3,46 e o
  percentual em tempo bom da sensibilidade passou de 78%–93% para 77%–92%. Municípios com mais de 500 dias sem dado: de 48
  para 80. Teste: `tests/test_limpeza_clima.py`.
- **Problema corrigido.** A página do município dividia as interrupções em tempo
  bom pelo total, inclusive as de dias sem dado, enquanto a história e o mapa
  usavam só os dias com medição. Toledo aparecia com 81,2% num lugar e 82,2% no
  outro; Primeiro de Maio, com 16% e 88%. Agora as duas telas usam
  `calcularParcelaEmTempoBom`, com a regra da metodologia.

**Testes.** `site/tests/percentual_em_tempo_bom.test.ts`.

## 5. Coerência dos números

**Como.** DEC e FEC recalculados a partir das interrupções (3 minutos ou mais,
sem expurgo, soma mensal de unidades consumidoras × horas dividida pelos
consumidores do conjunto) e comparação de cada total exibido com os dados.

**Resultado.**

| Conjunto | Ano | DEC recalculado | DEC oficial | FEC recalculado | FEC oficial |
|---|---|---|---|---|---|
| 15928 Toledo | 2024 | 6,01 | 5,97 | 3,78 | 3,76 |
| 15928 Toledo | 2025 (11 meses) | 6,36 | 6,36 | 4,58 | 4,58 |
| 15968 | 2024 | 6,49 | 6,56 | 4,16 | 4,18 |
| 15968 | 2025 (11 meses) | 6,02 | 5,99 | 4,60 | 4,59 |

Nenhuma diferença passa de 1,1% (a maior: conjunto 15968 em 2024, 6,49 contra 6,56). Com os expurgos, o DEC seria de 13 a 15 horas;
essa é a diferença entre as interrupções do site e o DEC, declarada na
metodologia.

Conferem: 399 municípios (todos os códigos do IBGE do Paraná, nenhum perdido ou
repetido), 5 distribuidoras escolhidas, 167 conjuntos no ranking de 2025, 35
acima do limite de DEC, Toledo com DEC 6,79 h e limite 7,00 h, e 3.458.029
interrupções de 2020 a 30/09/2026.

**Testes.** `site/tests/numeros_publicados.test.ts` compara parte dos números
escritos no README e nos registros de decisão com os dados processados.
`tests/test_dados_processados.py` confere a ligação município–conjunto e que os
dias classificados somam o período inteiro em cada município.

## 6. Causa das interrupções

**Como.** Contagem dos textos distintos do campo de fato gerador por ano e do
formato de cada um.

**Resultado.** Cada distribuidora escreve ORIGEM, TIPO, CAUSA e DETALHE de um
jeito: com hífen, ponto e vírgula, barra, hífen com espaços ou só espaço, e de
2020 a 2022 várias escrevem "NAO-PROGRAMADA". O pipeline dividia o texto só em
hífen. Proporção de interrupções com causa "Não classificada" no Paraná:

| Ano | Antes | Depois |
|---|---|---|
| 2020 | 81,3% | 0,9% |
| 2021 | 80,5% | 1,0% |
| 2022 | 33,2% | 1,0% |
| 2023 | 7,7% | 1,6% |
| 2024 | 7,4% | 1,3% |
| 2025 | 6,8% | 1,2% |

**Correção.** A leitura reconhece a origem e o tipo pelo nome. Os rótulos
"Manutenção programada" e "Alteração programada" passaram a "Manutenção" e
"Alteração", porque o formato de 2026 traz manutenção não programada e o tipo já
fica numa coluna própria. Totais, DEC, FEC, ranking e clima não mudaram; só a
divisão por causa.

**Testes.** `tests/test_limpeza_interrupcoes.py`, um caso para cada grafia
encontrada nos arquivos.

## 7. Conjuntos criados depois de 2020

**Como.** Para cada página, comparação das interrupções de 2020 e 2021 com as
de 2023 e do primeiro ano com indicadores de cada conjunto.

**Resultado.** 62 municípios têm 2020 ou 2021 com menos da metade das
interrupções de 2023. Em 61 deles, ao menos um conjunto da página só aparece
nos dados a partir de 2022 (os conjuntos têm o primeiro indicador publicado
em 2022). O caso restante (Ventania) não tem conjunto novo e fica como
publicado.

**Correção.** A página do município lista os conjuntos que começam depois de
2020 e diz que os anos anteriores não os incluem. São 66 páginas: as 61 com
queda e outras 5 em que o conjunto novo pesa pouco e a série não chega a cair
pela metade. A série não é
completada com estimativa. Testes: `site/tests/conjuntos_novos.test.ts` e
`site/tests/site_construido.test.ts`.

## 8. Metodologia

Pontos levantados na leitura como revisor de artigo, todos declarados agora na
metodologia do site e no README:
- "Interrupções por mil unidades consumidoras" dá o mesmo peso a um evento que
  atinge 1 unidade e a outro que atinge 5 mil, e soma o conjunto inteiro,
  inclusive a parte em municípios vizinhos. O texto avisa que o FEC mede a
  experiência do consumidor; a limitação fica registrada.
- Como 96% dos dias de conjunto com medição no estado são de tempo bom (94% em
  Toledo), o percentual de interrupções
  em tempo bom reflete em boa parte essa proporção. A estatística informativa é
  a razão por dia, que o site também mostra.
- "Tempo bom" inclui dias com menos de 50 mm de chuva e rajada abaixo de 60 km/h. A
  definição está na metodologia; um nome como "sem clima severo registrado"
  seria mais exato.
- A análise de sensibilidade varia só os limiares; não varia o mínimo de horas,
  a distância das estações nem a exigência das duas medições.

O que não foi auditado: os autos de infração e os contornos dos conjuntos.

## Registros de 2025 e de 2026 na área de concessão da Copel Distribuição (15/12/2026)

Fonte: ANEEL, Interrupções de energia elétrica nas redes de distribuição,
arquivos de 2025 e de 2026 gerados em 12/11/2026. Período: janeiro a setembro
de cada ano, sem junho, que falta no arquivo de 2025. Registros de 3 minutos ou
mais, sem as linhas idênticas.

No formato novo, o código da interrupção ganha um sufixo (`_2`, `_3`) quando o
mesmo evento é registrado de novo.

| | Registros | Em relação a 2025 |
|---|---:|---:|
| 2025 | 334.683 | |
| 2026, como no arquivo | 458.581 | +37% |
| 2026, um por código sem o sufixo | 415.540 | +24% |

Os registros repetidos pelo código são cerca de um terço da diferença. Os
arquivos não permitem dizer a que se deve o resto, e a tabela não descreve o
serviço prestado: compara quantidades de registros em dois formatos. Nas outras
distribuidoras do recorte o sufixo tem outro uso: na Cocel, na CPFL Santa Cruz e
na Pacto Energia PR todas as linhas têm. Retirar as repetições não tornaria 2026
comparável aos anos anteriores, e o ano continua fora das comparações.
