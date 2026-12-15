# Comparação: recálculo independente × dados publicados

Segunda rodada da verificação, em 14/12/2026, depois das correções do pipeline (commits
de80d86, c137591, fadaa41, 67125fd, 4c115f1 e 9d3dea6) e de `data/processed` reprocessado. As
regras novas foram implementadas **a partir do texto** da metodologia
(`site/src/pages/metodologia.astro`), do registro de decisão 0007 e de
`estacoes-de-fora-do-parana.md`, sem ler as funções novas do pipeline. O pipeline só foi
executado como caixa-preta, para confirmar a causa de uma divergência (seção abaixo).

Arquivos: `resultados/recalculo_independente.json` (estado, conjuntos e séries das páginas,
com as divergências explicadas) e `resultados/recalculo_independente_clima.json` (clima de
cada página). A lista completa de diferenças está em `resultados/divergencias.json`.

## Regras implementadas e leituras próprias do texto

1. **Sensibilidade:** em cada cenário, a estação do dia é escolhida com os limiares do próprio
   cenário.
2. **Exposição:** cada conjunto conta dias a partir do primeiro mês com DEC publicado. Um conjunto
   *extinto* para no fim do último mês com DEC. O texto não define "extinto"; a verificação usa:
   último DEC anterior ao último mês publicado pela mesma distribuidora. Conjunto sem nenhum DEC
   conta o período inteiro. A página conta a partir do conjunto mais antigo que a atende,
   antecessores incluídos.
3. **Hora do INMET:** a linha das H UTC vale de H−1 a H UTC; o dia é o do início dessa hora no
   horário de Brasília (deslocamento fixo de −4 h sobre o rótulo, porque o Paraná não tem horário
   de verão desde 2019).
4. **Estações:** todas as estações dos ZIP do INMET de PR, SC, SP e MS (estado lido do cabeçalho
   de cada arquivo); até 3, a até 100 km, a mais próxima sempre; em cada dia vale a primeira da
   ordem que serve (18 horas com chuva e rajada, ou registro severo com qualquer número de horas).
5. **Antecessores:** num município cujos conjuntos principais começaram todos depois de janeiro
   de 2020, entram os conjuntos que `indqual-municipio.csv` liga ao município e cujo último DEC é
   anterior ao início do mais antigo dos principais; cada um entra inteiro (série, consumidores e
   clima). No estado, conjunto sem sede no arquivo de 2026 usa o município mais populoso da
   ligação que tem página.
6. **Conjuntos da análise do estado:** todos os do recorte com indicadores ou com alguma
   interrupção contada (um conjunto sem DEC continua sendo do estado).
7. **Chuva do dia:** soma das horas arredondada a 0,1 mm (resolução do pluviômetro: 0,2 mm), para
   que a comparação com o limiar não dependa da ordem da soma em ponto flutuante.

## Critério

- Inteiros, textos, datas e valores lógicos: **igualdade exata**.
- Números reais: diferença de no máximo **0,0001** (um passo da quarta casa decimal, a
  precisão com que os dois lados gravam). Na prática, todo real que bate é igual até a quarta
  casa.

## O que foi comparado (152.216 valores)

| Bloco | Valores | Resultado |
|---|---:|---|
| Interrupções por ano no estado (total e não programadas, 2020–2026) | 14 | iguais |
| Meses sem interrupções no arquivo (Copel 06/2025, COCEL 08/2022) | 8 | iguais |
| Conjuntos acima do limite por ano | 28 | iguais |
| Interrupções fora das páginas por ano (`mapa.json`, `interrupcoes_fora_das_paginas_por_ano`) | 21 | iguais |
| DEC, FEC, limites, meses e consumidores (194 conjuntos, 1.165 conjunto-anos) | 6.990 | iguais |
| Ranking de 2025 (167 conjuntos) | 836 | iguais |
| Páginas: conjuntos principais, antecessores (60 em 39 páginas) e códigos das estações | 1.773 | iguais |
| Páginas: quantidade, não programadas, mediana, por mil e % em tempo bom (2.793 município-anos) | 13.965 | iguais |
| Clima das páginas: período | 798 | iguais |
| Clima das páginas: resumo por tipo de dia (dias, interrupções, unidades, mediana, por dia) | 7.182 | iguais |
| Clima das páginas: cobertura de cada ano | 11.172 | iguais |
| Clima das páginas: resumo por ano e tipo de dia | 44.478 | iguais |
| Clima das páginas: sensibilidade, 9 cenários | 35.910 | iguais (na segunda rodada, 40 diferentes; ver abaixo) |
| Clima das páginas: dias sem dado só com a estação mais próxima | 399 | iguais |
| Clima das páginas: 10 dias com mais interrupções (data, tipo, contagem, chuva, rajada, estação) | 23.940 | iguais |
| Clima das páginas: estações usadas (código, UF, distância em km, dias usados) | 4.492 | iguais |
| Estado: período, 194 conjuntos, 92.385 dias sem dado só com a mais próxima, maior distância (83 km), 9 cenários, 44 estações (UF e dias com medição), razão ajustada, razão por método e sensibilidade da cobertura | 209 | iguais |
| Último dia com interrupções | 1 | igual |

Conferência com os números oficiais: o site usa a soma dos valores mensais do arquivo de
indicadores da ANEEL. DEC, FEC e limites de todos os conjuntos e anos batem exatamente; **nenhuma
diferença acima de 2%** (nem abaixo).

Números de referência de hoje, iguais nos dois lados: Toledo, razão **3,6856**, 121 dias de clima
severo, 1.767 de tempo bom e 274 sem dado; estado, razão **3,4206** com tudo somado e **3,1182**
comparando cada conjunto com ele mesmo.

Números da segunda rodada (14/12/2026), antes de retirar os meses ausentes: Toledo de 01/01/2020 a 31/12/2025, razão
**3,7159**, **79,8544%** em tempo bom, 122 dias de clima severo, 1.797 de tempo bom e 273 sem
dado. No estado (194 conjuntos), razão **3,3971** e **88,3659%** em tempo bom. Nos 9 cenários, a
razão vai de 2,5659 a 3,7119 e o percentual de 76,82% a 92,44%, ou seja, "2,6 a 3,7 vezes" e
"77% a 92%", como publicado.

## Divergência nos dados reais: 40 valores, uma causa (corrigida no pipeline)

> **Situação em 14/12/2026, 21h.** As duas divergências abaixo eram erros do
> pipeline e foram corrigidas: a chuva do dia passou a ser arredondada a
> 0,1 mm (commit f98839e) e só é extinto o conjunto que para antes do último
> mês publicado pela distribuidora (commit 640f515). Depois disso, a
> verificação termina com **0 divergências** nos dados reais e na pasta de
> amostra, e o teste falha se qualquer diferença aparecer. O texto abaixo
> registra como cada uma foi achada.

**O que difere.** Cenário de 30 mm / 70 km/h nas páginas de Agudos do Sul (4100301), Campo do
Tenente (4104105), Piên (4119103), Quitandinha (4121208) e Rio Negro (4122305), as cinco que têm
a estação A862 (Rio Negrinho/SC) como a mais próxima. Em cada uma, um dia passa de tempo bom
(publicado) para clima severo (independente). Exemplo, Rio Negro:

| Campo | Pipeline | Independente |
|---|---:|---:|
| Dias de clima severo | 76 | 77 |
| Dias de tempo bom | 2.048 | 2.047 |
| Interrupções em clima severo | 5.396 | 5.487 |
| Razão | 2,9426 | 2,9574 |
| % em tempo bom | 90,1553 | 89,9892 |

**Por quê.** Em 30/09/2025 a A862 registrou 0,4 + 1,0 + 17,4 + 5,6 + 1,6 + 2,2 + 0,8 + 1,0 =
**30,0 mm** em 24 horas, com rajada máxima de 68,4 km/h. Nos outros cenários o dia é severo pela
rajada (68,4 ≥ 50 ou 60) ou não é severo pela chuva (30 < 40 e 50). Só em 30 mm / 70 km/h a
classificação depende de a chuva chegar a 30 mm. O pipeline soma as horas em ponto flutuante
e obtém **29,999999999999996**, que fica abaixo do limiar. Confirmado rodando, como
caixa-preta, `ler_medicoes_horarias_do_inmet` e `resumir_clima_por_dia` sobre os arquivos da
A862: o valor do dia é `29.999999999999996`. Mudando só esse dia para 29,99 mm, o recálculo
reproduz o número publicado de Rio Negro.

**Qual lado está certo.** O independente. Os valores horários são decimais com uma casa; a chuva
do dia é 30,0 mm e atinge o limiar de 30 mm. Recomendação: arredondar a chuva diária a 0,1 mm
antes de comparar com o limiar (ou comparar com uma folga menor que meio décimo). O resultado
da soma depende da ordem: somando com o pandas na ordem das horas, outros 12 dias de estação
(A874, A701, A714 e outras) também ficam logo abaixo de 30, 40 ou 50 mm, enquanto este não
fica. Por isso o arredondamento é necessário, e não só neste dia. Nenhum desses 12 muda número
publicado hoje.

As 40 diferenças estão em `divergencias_explicadas`, cada uma com o valor publicado, o valor
independente e a explicação. O teste falha se aparecer outra, se um desses valores mudar ou se
alguma delas deixar de existir.

## Divergência na pasta de amostra dos testes: 10 valores, outra leitura de "extinto" (corrigida no pipeline)

O teste `test_pipeline_e_verificacao_concordam_na_pasta_de_amostra` roda o pipeline e a
verificação sobre a pasta de amostra (`tests/amostras.py`). Sobram 10 valores, fixados no teste,
todos na análise do estado:

| Campo | Pipeline | Independente |
|---|---:|---:|
| Dias sem dado (em cada um dos 9 cenários) | 2.827 | 2.919 |
| Dias sem dado só com a estação mais próxima | 2.829 | 2.921 |

Na amostra, o arquivo de indicadores termina em 09/2025 para a distribuidora inteira. O pipeline
encerra o conjunto 15928 em 30/09/2025, como se tivesse sido extinto; a verificação não o
encerra, porque nenhum conjunto da distribuidora tem DEC depois disso: o arquivo é que acaba
ali. A diferença é de 92 dias de conjunto (01/10 a 31/12/2025). A conta: 2.192 dias do 15968
(sem DEC, período inteiro, igual nos dois) + 639 (pipeline) ou 731 (independente) do 15928.

**Qual lado está certo.** Pelo texto ("um conjunto extinto para no último mês com DEC"), o
independente: o 15928 não foi extinto. Nos dados reais não faz diferença, porque o DEC vai até
2026 e a análise para em 31/12/2025. Mas em qualquer atualização em que o arquivo de indicadores
ainda não tenha os últimos meses do período (por exemplo, no começo de um ano), o pipeline cortaria
esses dias de **todos** os conjuntos, sem aviso. Recomendação: definir "extinto" no texto e
no código pela comparação com o último mês publicado pela distribuidora.

## O que continua fora da comparação

- Textos e nomes: nome das estações e dos conjuntos, nomes e endereços das páginas, população,
  municípios atendidos e sigla da distribuidora no ranking e no mapa.
- Dentro das páginas: distribuição por faixa de duração, por causa, compensações por conjunto,
  e os indicadores dentro de `conjuntos_antecessores` (são os mesmos de `mapa.json`, comparados
  por conjunto).
- `clima_do_estado.estacoes`: latitude, longitude e nome (comparados só código, UF e dias com
  medição).
- `distribuidoras.json`: compensações por ano, autos de infração e quantidade de conjuntos por
  distribuidora; `metadados.json`; `mapa.json`: `anos`, `anos_incompletos` e
  `municipios_sem_dados`.
- Contornos (BDGD) e malha do IBGE.
- Os endereços exatos dos arquivos da ANEEL (não registrados pelo pipeline) e se as cópias locais
  ainda são iguais às do servidor (sem acesso à internet nesta verificação).

## Situação dos pontos da rodada anterior

| Ponto | Situação |
|---|---|
| Sensibilidade escolhia a estação com os limiares em uso | Corrigido; agora bate |
| Interrupções de conjuntos extintos fora das páginas (15,8% em 2020) | Corrigido com antecessores: 6,5% em 2020, 6,1% em 2021, cerca de 2% depois; publicado na metodologia |
| Análise do estado sem os conjuntos extintos | Corrigido: 194 conjuntos, com sede pela população quando falta a de 2026 |
| Dias de conjunto antes da criação | Corrigido; ver a divergência da amostra sobre o fim |
| Só estações do Paraná | Corrigido: PR, SC, SP e MS |
| Convenção da hora do INMET | Corrigido e declarado. Com a convenção antiga, a razão do estado seria 3,4340 e a de Toledo 3,7287 |
| 3,74 na auditoria anterior | Corrigido para 3,73 |
| 49 linhas da Copel sem conjunto em 2026 | Em aberto, não declarado (0,01%) |
| DEC e FEC refeitos das interrupções acima de 2% sem explicação | Em aberto (não é número do site); lista em `analises_complementares.json` |
| 2026 no mapa apesar de "fora da análise de clima" | Em aberto (texto amplo demais) |

Também em aberto: o registro de decisão 0007 ainda diz que "um registro severo **da estação mais
próxima**" vale com poucas horas. A metodologia e o pipeline aplicam a regra a **qualquer
estação da lista**, e a verificação segue a metodologia.

## DEC e FEC refeitos a partir das interrupções (não publicados)

Mesma conta da rodada anterior, porque as regras não mudaram:

- de 2020 a 2024, entre 156 e 165 conjuntos por ano ficam dentro de 2% ou do arredondamento
  mensal;
- em 2025, 139 conjuntos só diferem por causa de junho, que falta no arquivo de interrupções da
  Copel;
- ficam sem explicação, no DEC ou no FEC, 10, 12, 7, 10, 6 e 28 conjuntos de 2020 a 2025, e 150
  em 2026, coerente com o formato novo do arquivo.

O site publica o DEC oficial, que bate exatamente.
