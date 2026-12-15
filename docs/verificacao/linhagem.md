# Linhagem: do arquivo bruto ao número publicado

Verificação independente feita em 14/12/2026 sobre os arquivos de `data/raw` baixados em
13/12/2026 (ver `fontes.md`); atualizada na segunda rodada, depois das correções do pipeline (a
limpeza não mudou; mudaram a agregação, a exposição e o clima). As contagens saem de `python -m verificacao` e estão em
`resultados/linhagem.json` e `resultados/analises_complementares.json`; nenhuma função do
pipeline foi usada. "Recorte" = as cinco distribuidoras de `config/projeto.toml` (pelo CNPJ) e os
conjuntos elétricos que a ligação da ANEEL (`indqual-municipio.csv`) associa a algum município do
Paraná (818 conjuntos, dos quais 194 são das cinco distribuidoras).

## Interrupções, por arquivo anual

| Etapa | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1. Linhas no arquivo (país) | 7.877.615 | 7.810.670 | 8.495.616 | 9.177.911 | 9.211.251 | 19.424.656 | 7.797.480 |
| 2. Das cinco distribuidoras | 701.251 | 705.318 | 741.659 | 868.487 | 802.821 | 1.702.064 | 713.705 |
| 3. Em conjuntos ligados ao PR | 586.644 | 587.084 | 615.973 | 715.516 | 663.992 | 1.405.278 | 573.104 |
| 4. Sem linhas inteiramente iguais | 586.621 | 587.015 | 615.931 | 715.493 | 663.386 | 702.596 | 573.104 |
| 5. Início no ano e datas legíveis | 586.621 | 587.015 | 615.931 | 715.493 | 663.386 | 702.596 | 573.104 |
| 6. Duração de 3 minutos ou mais (publicado) | **440.544** | **436.987** | **479.397** | **548.086** | **502.754** | **524.163** | **526.098** |
| 6a. das quais não programadas | 412.016 | 407.795 | 449.607 | 518.765 | 469.836 | 491.927 | 498.826 |
| 6b. das quais programadas | 28.528 | 29.192 | 29.790 | 29.321 | 32.918 | 32.236 | 27.272 |

A linha 6 é exatamente a série `interrupcoes_por_ano` de `data/processed/distribuidoras.json`
(igualdade inteira nos 7 anos, e também nas não programadas).

### Motivo de cada redução

**1 → 2 (outras distribuidoras).** Escolha declarada do recorte. Ficam fora, entre outras, as
linhas de CELESC e ELETROCAR em conjuntos ligados ao PR: 5.373 (2020), 5.110, 7.168, 8.125, 6.996,
14.484 (2025, arquivo duplicado) e 5.834 (2026). A metodologia declara que CELESC, CERAL e
CASTRO-DIS ficam fora; CERAL e CASTRO não têm nenhuma linha em conjunto ligado ao PR. A ELETROCAR
(distribuidora gaúcha) só aparece porque a ligação da ANEEL associa o conjunto 14435 a Colorado e
Sarandi (PR), o que parece erro do arquivo de ligação; não afeta nada, porque o CNPJ não é do
recorte.

**2 → 3 (conjuntos fora do Paraná).** ESS e CPFL Jaguari atendem também São Paulo: 77.932 e 36.675
linhas em 2020 (até 216.316 e 80.470 em 2025) são de conjuntos sem nenhum município paranaense.
Remoção correta. Em 2026 há ainda **49 linhas da Copel com conjunto "0"** (sem conjunto), em
Cascavel, Campo do Tenente, Itapejara d'Oeste e Maringá (códigos 4104808, 4104105, 4111209, 4115200),
de fevereiro a julho. Elas não podem ser atribuídas a um conjunto e saem de todos os números,
inclusive do total do estado, sem aviso. Efeito: 0,01% do total de 2026; não declarado.

**3 → 4 (linhas inteiramente iguais).** Comparação de todas as colunas do arquivo
(`SELECT DISTINCT *`). Saem 23, 69, 42, 23, 606, 702.682 e 0 linhas. O arquivo de 2025 traz cada
linha pelo menos duas vezes (702.567 linhas aparecem 2 vezes, 27 aparecem 4, 1 aparece 6 e 1
aparece 30), ou seja, o arquivo inteiro está em dobro e as poucas linhas que já eram repetidas nos
outros anos aparecem em quádruplo. Conferido que nada válido sai: contar linhas distintas sobre
todas as colunas brutas ou sobre as colunas que o pipeline guarda dá o mesmo número em todos os
anos; o identificador da interrupção entra na comparação, então duas interrupções simultâneas com
identificadores diferentes continuam sendo duas.

**4 → 5 (datas).** Nenhuma linha do recorte tem início ou fim ausente ou ilegível, início fora do
ano do arquivo ou fim antes do início. O arquivo de 2026 tem 20.299 linhas com início e fim vazios
no país, **todas da CELESC** e nenhuma com código de município do Paraná; o pipeline nem as lê
(filtra o CNPJ antes). Para o recorte não há o que declarar; se um dia o recorte incluir a CELESC,
essas linhas precisam de aviso, porque hoje sairiam caladas pelo filtro de ano.

**5 → 6 (duração).** Regra declarada (PRODIST, Módulo 8): só entram interrupções de 3 minutos ou
mais (180 segundos, com a precisão de segundos do arquivo). Saem, por ano, de 49 mil a 81 mil
linhas com duração zero (início igual ao fim; nenhuma em 2026) e de 47 mil a 110 mil entre 1
segundo e 3 minutos. É a maior redução do pipeline (cerca de 25% das linhas até 2025), e está de
acordo com a regra declarada. Não sai nenhuma por duração longa: 3, 1, 0, 3, 0, 1 e 218 linhas
passam de 30 dias e continuam contadas, como a metodologia declara.

### Quase duplicatas (mesmo identificador, conjunto, início e fim)

Depois da remoção de linhas inteiramente iguais, ainda há grupos de linhas com o mesmo
identificador, conjunto, início e fim. No recorte (conjuntos do PR):

| Ano | Grupos | Linhas a mais | Linhas a mais com 3 min ou mais | Grupos com unidades atingidas diferentes | Com alimentador diferente | Com expurgo diferente |
|---|---:|---:|---:|---:|---:|---:|
| 2020 | 307 | 330 | 311 | 307 | 42 | 0 |
| 2021 | 292 | 324 | 286 | 292 | 23 | 0 |
| 2022 | 270 | 289 | 281 | 270 | 7 | 0 |
| 2023 | 345 | 387 | 366 | 345 | 19 | 0 |
| 2024 | 325 | 363 | 340 | 321 | 5 | 37 |
| 2025 | 613 | 652 | 583 | 609 | 6 | 35 |
| 2026 | 0 | 0 | 0 | 0 | 0 | 0 |

Os números do coordenador (867 em 2020, 1.303 em 2025) contam as cinco distribuidoras inteiras,
inclusive os conjuntos de São Paulo da ESS e da CPFL Jaguari, porque o pipeline padroniza o arquivo
antes de filtrar os conjuntos; refeita essa conta aqui, dá 870 e 1.307 linhas a mais. A causa
(fato gerador) e o tipo nunca diferem dentro do grupo; o que difere é quase sempre o número de
unidades atingidas, às vezes o alimentador. O padrão (exemplo: ordem 1011930851, conjunto 14627,
mesma hora, 1.061 e 5 unidades) é o de uma mesma ordem registrada por trecho de rede ou por
equipamento, com consumidores diferentes em cada linha: não são cópias. O teste com o FEC oficial é
inconclusivo (somar todas as linhas erra menos no total, 8,3 contra 14,2 de erro absoluto somado
em 990 conjunto-meses, mas juntar erra menos em mais meses, 524 contra 417), então a contagem
"uma linha, uma interrupção" do site é defensável. **Efeito nos números publicados, se cada grupo
contasse uma vez** (números da segunda rodada, de 14/12/2026, anteriores aos atuais): Toledo, razão de 3,7159 para 3,7157 e tempo bom de
79,85% para 79,86%; Paraná, razão de 3,3971 para 3,3961 e tempo bom de 88,37% para 88,37%.
Irrelevante para as conclusões.

## Da linha contada ao número agregado

- **Total do estado:** soma direta da linha 6, cada conjunto uma vez.
- **Páginas de município:** 399 páginas, 151 conjuntos distintos como "principais" (regra dos
  80% com as interrupções de 2026 que informam município; 399 municípios do PR e 22 de fora
  aparecem nessa tabela). Em 39 páginas, todas atendidas só por conjuntos criados em 2022, entram
  também 60 pares página–conjunto antecessor (conjuntos extintos que a ligação da ANEEL associa ao
  município), cada antecessor inteiro. Ficam em nenhuma página, mas no total do estado, as
  interrupções de conjuntos que não são principais nem antecessores: 28.430 (6,5%) em 2020,
  26.722 (6,1%) em 2021 e de 10.822 a 11.994 (2,1% a 2,3%) de 2022 a 2026. Os números batem com
  a tabela que a metodologia publica (`interrupcoes_fora_das_paginas_por_ano`).
- **Período de cada página:** começa no primeiro mês com DEC do conjunto mais antigo da página,
  antecessores incluídos (798 períodos comparados, todos iguais).
- **Análise de clima do estado:** 194 conjuntos (todos os do recorte com indicadores ou com
  interrupção contada). A sede é o município com mais interrupções no arquivo de 2026; para os
  extintos, o município mais populoso da ligação que tem página. Cada conjunto conta só os dias
  em que existiu, do primeiro ao último mês com DEC.
- **Clima de 2026:** as 498.826 não programadas de 2026 ficam fora do resumo, da sensibilidade e
  dos dias com mais interrupções, como declarado; entram no resumo por ano e no mapa.
- **Programadas:** ficam fora da comparação de clima, como declarado (28 mil a 33 mil por ano).

## Indicadores, limites e clima

| Arquivo | Linhas no arquivo | Do recorte | Distintas | Valores divergentes entre cópias | Resultado |
|---|---:|---:|---:|---:|---|
| Indicadores (DEC, FEC, consumidores) 2020–2029 | 8.797.337 | 693.686 (cinco CNPJs, 2020+) | 272.131 (194 conjuntos do PR) | 0 | 1.165 conjunto-anos |
| Limites | 428.210 | 29.390 | 15.074 | 0 | limite por conjunto, indicador e ano |

O arquivo de indicadores traz cada valor mensal duas vezes, sempre com o mesmo valor; a remoção
não perde nada. Nenhum conjunto do recorte sem limite tem limite publicado sob outro CNPJ.

INMET (estações de PR, SC, SP e MS, horas lidas direto dos ZIP; o estado vem do cabeçalho de
cada arquivo): 137 estações ao todo, de 114 a 138 por ano, com 0,94 a 1,21 milhão de linhas
horárias por ano. Nos anos completos, as horas com chuva e rajada medidas vão de 510 mil (2021) a 820 mil (2023).
Nenhum instante aparece em dois arquivos anuais. Cada linha das H UTC vale para a hora que
termina em H; o dia é o do início dessa hora no horário de Brasília. Saem do resumo diário só os
dias sem nenhuma medição de chuva nem de rajada (ficam 247.326 dias de estação). Das 137
estações, 44 valem para algum município; são as que `clima_do_estado.json` lista.

## Conclusão sobre remoções

Nenhum dado válido foi removido por engano nas etapas de limpeza: duplicatas são cópias exatas,
o corte de duração segue a regra declarada, e os filtros de distribuidora e de conjunto fazem o
que o texto diz. Os cortes na agregação que a primeira rodada apontou foram corrigidos: conjuntos
extintos entram nas páginas como antecessores e na análise do estado, e as estações dos estados
vizinhos entram na escolha. Continuam em aberto: as 49 linhas da Copel sem conjunto em 2026
(0,01%, não declaradas) e as interrupções que ficam fora de qualquer página (6,5% em 2020, cerca
de 2% depois), agora declaradas na metodologia.
