# Registro de afirmações

Inventário das frases do site, do README e dos documentos que trazem número,
comparação ou conclusão, com o dado que sustenta cada uma, o período, o teste
que a garante e o status. Conferência feita em `14/12/2026` contra
`data/processed` (gerado em `14/12/2026`) e contra o site construído em
`site/dist`. Os números estáticos foram conferidos um a um. Nas frases montadas
a partir dos dados, há um registro por modelo de frase, e o exemplo usa
Toledo ou o estado.

## Situação depois das correções (`15/12/2026`)

| Status | Quantidade |
|---|---|
| verificada | 63 |
| corrigida | 29 |
| removida | 7 |
| histórica (número de uma etapa anterior, não exibido no site) | 20 |
| fora do escopo (estimativa de registro de decisão) | 1 |
| sem teste (o número bate com o dado, mas nenhum teste o fixa um a um) | 103 |

Nenhuma afirmação ficou "divergente" ou "sem fonte". As 103 "sem teste" são
quase todas frases montadas a partir dos dados (um modelo por frase, com o
exemplo de Toledo ou do estado). Elas passaram a ter garantia em três testes:

- `site/tests/numeros_exibidos.test.ts` lê as páginas construídas de Toledo e
  de cinco municípios fixos, do clima e do ranking, e confere que cada número
  aparece com o valor de `data/processed` e a formatação da regra única;
- `site/tests/arredondamento.test.ts` impede que um mesmo valor apareça com
  arredondamentos diferentes;
- `tests/test_verificacao_independente.py` compara `data/processed` com o
  recálculo independente (152.216 valores) e roda, na integração contínua, o
  pipeline e a segunda implementação lado a lado sobre a amostra.

O status de cada linha abaixo foi mantido como estava quando a frase é
garantida por um desses testes de forma geral, e não um a um; as linhas
corrigidas citam o commit ou o teste. As decisões da revisão de linguagem
estão em `relatorio-verificacao.md`.

## Como ler

- **Onde**: arquivo e linha do texto-fonte. Nos modelos do site, o arquivo
  `.astro` ou `.ts` que monta a frase; o resultado aparece em `site/dist`.
- **Texto**: o texto exato, ou o modelo com `{campo}` e o valor de hoje entre
  colchetes.
- **Dado**: arquivo de `data/processed` e campo (ou a conta feita). "`D/`" abrevia
  `data/processed/`.
- **Teste**: arquivo e nome do teste que quebra se o número mudar. Abreviações:
  NP = `site/tests/numeros_publicados.test.ts`; SC =
  `site/tests/site_construido.test.ts`; AR = `site/tests/arredondamento.test.ts`;
  TDP = `tests/test_dados_processados.py`; TP = `tests/test_pipeline.py`.
  TP roda sobre dados de exemplo (fixture `pasta_processada`) e não garante os
  números publicados; quando é o único teste, o status é "sem teste".
- **Status**:
  - **verificada**: o número bate com o dado e um teste garante.
  - **sem teste**: bate, mas nenhum teste garante.
  - **divergente**: não bate; a coluna traz o valor certo.
  - **sem fonte**: nenhum arquivo versionado (dados, configuração ou site
    construído) sustenta o número. Deve sair, ou o dado deve ser publicado
    (por exemplo em `docs/verificacao/resultados`) e citado.

## Resumo

| Status | Quantidade |
|---|---|
| verificada | 51 |
| sem teste | 104 |
| divergente | 27 |
| sem fonte | 36 |
| **Total** | **218** |

Observações gerais:

- `site/tests/numeros_publicados.test.ts` cobre só quatro afirmações escritas à
  mão: 399 municípios e 35 conjuntos no README, 277 dias em Toledo no README,
  "passam de 277 para 274" e as faixas 2,4–3,3 vezes e 77%–92% no ADR 0007.
  A auditoria (linha 166) diz que ele "compara os números escritos no README e
  nos registros de decisão", o que exagera a cobertura (A111).
- Em `14/12/2026`, `pytest` coleta 308 testes; 4 falham, todos em
  `tests/test_verificacao_independente.py`.
- `docs/auditoria-dados.md` é um relatório datado: boa parte dos números
  descreve o estado anterior às correções e não pode ser conferida nos dados
  atuais. Esses itens estão como "sem fonte (histórico)".

## `README.md`

| ID | Onde | Texto | Dado | Período | Teste | Status |
|---|---|---|---|---|---|---|
| A001 | `README.md`:18 | "os 35 conjuntos elétricos acima do limite de DEC" (texto alternativo do GIF) | `D/ranking_de_conjuntos.json`: conjuntos com `razao_de_dec` > 1 = 35 | 2025 (não citado) | NP "o README cita o número de municípios e de conjuntos acima do limite que estão nos dados" | verificada (falta o ano) |
| A002 | `README.md`:20 | "Ver demonstração completa (1 min 30 s)" · "versão de celular (38 s)" | `docs/capturas/demo-completa.mp4` = 90,1 s; demo-celular.mp4 = 37,8 s | — | nenhum | sem teste |
| A003 | `README.md`:30 | "para cada um dos 399 municípios do Paraná" | `D/metadados.json` `quantidade_de_municipios`; `D/mapa.json` `municipios` (399) | — | NP (mesmo teste de A001); TDP `test_cada_municipio_aparece_uma_vez_no_mapa_e_todos_sao_do_parana` | verificada |
| A004 | `README.md`:30 | "A página inicial conta o Paraná em três passos" | `site/src/components/historia/MapaDaHistoria.astro` (3 passos do estado) | — | nenhum | sem teste |
| A005 | `README.md`:34 | "arquivos com milhões de linhas" | só em `docs/auditoria-dados.md`:30 (1.405.278 linhas brutas em 2025); nada em `data/processed` | 2025 | nenhum | verificada (`docs/verificacao/linhagem.md`: milhões de linhas por arquivo anual) |
| A006 | `README.md`:65 | "a inicial carrega 77 kB comprimidos" | gzip do JavaScript da página inicial (método de SC) = 84.070 bytes | build de `14/12/2026` | SC "o JavaScript da página inicial fica dentro do limite, comprimido" (só garante ≤ 90 kB) | corrigida (84 kB; teste NP "o JavaScript da página inicial citado no README") |
| A007 | `README.md`:74 | "A estação mais próxima de Toledo ficou 277 dias sem medir chuva e rajada." | `D/municipios/toledo.json` `clima.dias_sem_dado_so_com_a_estacao_mais_proxima` = 277 | `01/01/2020` a `31/12/2025` (não citado) | NP "os dias sem medição de Toledo citados no README e no registro de decisão batem com os dados" | verificada (falta o período; são dias com menos de 18 h de chuva e rajada medidas, não dias "sem medir") |
| A008 | `README.md`:74 | "(até 3, a até 100 km)" | `D/metadados.json` `escolha_de_estacoes` (3; 100,0) | — | nenhum | sem teste |
| A009 | `README.md`:74 | "os dias sem dado passam de 277 para 274" | `toledo.json` `clima.resumo[sem_dado_meteorologico].dias` = 274 | 2020–2025 | nenhum (NP confere essa frase só no ADR 0007) | sem teste |
| A010 | `README.md`:75 | "A comparação foi refeita com nove combinações de chuva e rajada; a conclusão se mantém em todas." | `D/clima_do_estado.json` `sensibilidade` (9 linhas; razão > 1 e percentual em tempo bom > 50% em todas) | 2020–2025 | `site/tests/dados_do_mapa.test.ts` "a conclusão se mantém quando todas as combinações apontam para o mesmo lado" (testa a função, não os dados) | sem teste |
| A011 | `README.md`:76 | "até somarem 80%" (e `README.md`:128-130) | `D/metadados.json` `escolha_de_conjuntos.parcela_minima_das_interrupcoes` = 0,8 | interrupções de 2026 | nenhum | sem teste |
| A012 | `README.md`:76 | "os arquivos informam o município desde 2026" | regra da fonte; nenhum campo | — | nenhum | sem teste |
| A013 | `README.md`:77 | "Cinco distribuidoras, dois formatos de arquivo" | `D/metadados.json` `distribuidoras` (5) | — | NP (afirma `distribuidoras.length` = 5) | verificada |
| A014 | `README.md`:78 | "um orçamento de 90 kB de JavaScript verificado por teste" | SC `LIMITE_DE_JAVASCRIPT_COMPRIMIDO_EM_BYTES` = 90.000 | — | SC "o JavaScript da página inicial fica dentro do limite, comprimido" | verificada |
| A015 | `README.md`:80 | "DEC e FEC recalculados (diferença de até 1% do oficial)" | `docs/auditoria-dados.md`:150-155: conjunto 15968, 2024, DEC 6,49 recalculado × 6,56 oficial = 1,07% | 2024–2025, 4 pares conjunto-ano | nenhum | corrigida ("até 1,1%") |
| A016 | `README.md`:80 | "20 dias de clima conferidos à mão" | `docs/auditoria-dados.md`:109-114: 20 dias sorteados, comparados com leitura reescrita em código | — | nenhum | corrigida ("conferidos um a um contra o arquivo bruto") |
| A017 | `README.md`:80 | "Ela achou a causa lida errado em 81% das interrupções de 2020" | `docs/auditoria-dados.md`:183 (81,3%); nada em `data/processed` | 2020 | nenhum | histórica (número da auditoria de `14/12/2026`, manhã; não exibido no site; nota no topo da auditoria) |
| A018 | `README.md`:80 | "e dois meses ausentes nos arquivos" | `D/distribuidoras.json` `meses_sem_interrupcoes_no_arquivo` (2) | 2022, 2025 | SC "os meses que faltam nos arquivos aparecem ao lado dos totais da página inicial e do município" | verificada |
| A019 | `README.md`:87 | "285, cobertura de 97%" | `pytest --collect-only`: 308 testes; cobertura medida em `14/12/2026`: 97% | `14/12/2026` | `pyproject.toml` `fail_under = 90` (só o mínimo) | removida (contagem que envelhece; a cobertura mínima de 90% é garantida pela CI) |
| A020 | `README.md`:87 | "complexidade máxima 8 e funções de até 40 linhas" | `pyproject.toml` `max-complexity = 8`; `tests/test_estrutura_do_codigo.py` `MAXIMO_DE_LINHAS_POR_FUNCAO = 40` | — | ruff; `tests/test_estrutura_do_codigo.py` | verificada |
| A021 | `README.md`:88 | "12 tabelas, do bruto ao agregado" | `src/caiualuz/esquemas.py` (contagem não conferida; `docs/verificacao/esquemas.md` em reescrita) | — | nenhum que fixe a quantidade | sem teste |
| A022 | `README.md`:89 | "63 de regras (node --test)" | `npm test` em `14/12/2026`: 65 testes | `14/12/2026` | — | removida (idem A019) |
| A023 | `README.md`:89 | "71 do site construído e no navegador" | `npm run test:site`: 34 executados sem navegador + navegador (31, contagem estática) + acessibilidade (15, contagem estática) ≈ 80 | `14/12/2026` | — | removida (idem A019) |
| A024 | `README.md`:89 | "14 de regressão com 10 capturas de referência" | `site/tests/regressao.test.ts` (4 testes + 2 telas × 5 capturas); `site/tests/capturas-de-referencia` (10 arquivos) | — | nenhum | sem teste |
| A025 | `README.md`:90 | "complexidade máxima 8, funções de até 40 linhas e no máximo 5 parâmetros" | `site/eslint.config.mjs` | — | `npm run estrutura` | verificada |
| A026 | `README.md`:92 | "desempenho 90 e acessibilidade 100 em quatro páginas" | `site/lighthouserc.json` (`minScore` 0,9 e 1; 4 endereços) | — | Lighthouse CI | verificada |
| A027 | `README.md`:92 | "Hoje: desempenho 94 no início e 100 nas outras três; acessibilidade, boas práticas e SEO 100 em todas" | nenhum relatório versionado | — | nenhum | removida (fica o mínimo garantido pelo Lighthouse CI) |
| A028 | `README.md`:93 | "83 kB, com orçamento de 90 kB verificado por teste" | 84.070 bytes | build de `14/12/2026` | SC (≤ 90 kB) | corrigida (idem A006) |
| A029 | `README.md`:94 | "metodologia e fontes só com o botão de tema (1 kB)" | `site/dist/tema.js`: 984 bytes comprimido | — | SC "as páginas de leitura não carregam o GSAP nem o mapa" | verificada |
| A030 | `README.md`:95 e 207 | "links internos e âncoras das 405 páginas"; "gera as 405 páginas" | `site/dist`: 405 arquivos index.html | — | nenhum | sem teste |
| A031 | `README.md`:95 | "426 links externos toda madrugada" | `site/.cache/links-externos.json` (426 endereços) | — | nenhum que fixe o número | sem teste |
| A032 | `README.md`:96 | "nenhuma violação WCAG 2.2 A e AA em 7 páginas, nos temas claro e escuro" | `site/tests/acessibilidade.test.ts` (7 endereços; a página inicial só no tema escuro) | — | `site/tests/acessibilidade.test.ts` | verificada |
| A033 | `README.md`:101 | "Cada gráfico do site mostra a fonte e a data dos dados." | `site/src/components/FonteDosDados.astro`; `D/metadados.json` `fontes.*.atualizado_em` | — | `site/tests/verificar_site.test.ts` "acusa a falta dos avisos, da descrição, da fonte da figura e scripts proibidos" | verificada (BDGD e malha do IBGE sem data: "não muda entre atualizações") |
| A034 | `README.md`:116 | "só baixa os arquivos consolidados, uma vez por semana" | `.github/workflows/atualizar-dados.yml` `cron: "0 9 * * 1"` | — | nenhum | sem teste |
| A035 | `README.md`:132-133 | "Ano com menos de 12 meses é marcado como incompleto e fica fora do ranking." | `D/municipios/`*.json `indicadores_por_ano[].meses_com_dado`, `ano_completo`; `D/ranking_de_conjuntos.json` `ano_de_referencia` = 2025 | — | TP `test_ranking_usa_o_ultimo_ano_completo` (fixture) | sem teste |
| A036 | `README.md`:136 | "Contam as de 3 minutos ou mais" | regra do pipeline (`src/caiualuz/limpeza`) | — | nenhum nos dados publicados | sem teste |
| A037 | `README.md`:141-142 | "medido chuva e rajada em ao menos 18 horas (até 3 estações, a até 100 km)" | `D/metadados.json` `limiares_de_clima.minimo_de_horas_medidas_por_dia` = 18; `escolha_de_estacoes` | — | TP `test_metadados_registram_data_limiares_e_data_de_cada_fonte` (fixture) | sem teste |
| A038 | `README.md`:143-144 | "rajada de 60 `km/h` ou mais, ou chuva de 50 mm ou mais" | `D/metadados.json` `limiares_de_clima` (60,0; 50,0) | — | idem | sem teste |
| A039 | `README.md`:146 e 155 | "30, 40 e 50 mm e 50, 60 e 70 `km/h`"; "A tabela com as nove combinações" | `D/clima_do_estado.json` `sensibilidade[].chuva_em_milimetros_por_dia`, `rajada_em_quilometros_por_hora` | 2020–2025 | nenhum | sem teste |
| A040 | `README.md`:147 | "Seis faixas de cor com aproximadamente o mesmo número de municípios, iguais em todos os anos." | `site/dist/mapa/dados.json` (limites 90, 115, 135, 160, 200); de 378 a 424 municípios-ano por faixa em 2020–2025 | 2020–2026 | SC "municípios com valor maior nunca ficam em faixa mais clara" (6 faixas) | verificada |
| A041 | `README.md`:171-172 | "Ficam fora do recorte outras distribuidoras com conjuntos no Paraná (CELESC, CERAL-DIS e CASTRO-DIS, nas siglas da ANEEL)" | nada em `data/processed` (vem da auditoria) | — | SC "a metodologia declara o recorte de distribuidoras e os limites conhecidos da análise" (confere só o texto) | verificada pela auditoria no arquivo bruto de ligação (`indqual-municipio`) |
| A042 | `README.md`:179-181 | "O arquivo de interrupções de 2025 não traz junho da Copel, e o de 2022 não traz agosto da COCEL." | `D/distribuidoras.json` `meses_sem_interrupcoes_no_arquivo` | 2022, 2025 | SC (mesmo teste de A018) | verificada |
| A043 | `README.md`:184-185 | "Em 66 municípios há conjuntos que só aparecem nos dados a partir de 2021, 2022 ou 2023." | `D/municipios/`*.json: 66 páginas com conjunto cujo primeiro ano de indicador é posterior a 2020; nos 82 casos esse ano é 2022 | 2020–2026 | `site/tests/conjuntos_novos.test.ts` (função); SC "a página de um município com conjunto criado depois de 2020 avisa a quebra da série ou o antecessor" (2 municípios) | corrigida ("a partir de 2022") |
| A044 | `README.md`:185-186 | "Em 39 deles, todos os conjuntos são novos" | `D/municipios/`*.json: 39 com todos os conjuntos novos (os mesmos 39 com `conjuntos_antecessores`) | — | nenhum | sem teste |
| A045 | `README.md`:191-192 | "6,5% em 2020, 6,1% em 2021 e cerca de 2% de 2022 em diante" | `D/mapa.json` `interrupcoes_fora_das_paginas_por_ano[].percentual_fora_das_paginas` (6,5; 6,1; 2,3; 2,1; 2,2; 2,3; 2,1) | 2020–2026 | TP `test_mapa_conta_por_ano_as_interrupcoes_que_nao_estao_em_nenhuma_pagina` (fixture) | sem teste |

## Registros de decisão (`docs/adr`)

| ID | Onde | Texto | Dado | Período | Teste | Status |
|---|---|---|---|---|---|---|
| A046 | 0001:10 | "a não ser um script de 1 kB para o botão de tema" | `site/dist/tema.js`: 984 bytes comprimido | — | SC (mesmo teste de A029) | verificada |
| A047 | 0001:16 | "Página inicial com 77 kB de JavaScript comprimido" | 84.070 bytes | build de `14/12/2026` | SC (≤ 90 kB) | corrigida (84 kB) |
| A048 | 0001:16-17 | "desempenho Lighthouse 96 no celular simulado" | nenhum relatório versionado | — | nenhum | removida (idem A027) |
| A049 | 0002:3 | "O mapa tem 399 municípios." | `D/metadados.json`; `D/mapa.json` | — | TDP (mesmo teste de A003) | verificada |
| A050 | 0002:15 | "Plotly: mais de 1 MB por página." | nenhum | — | nenhum | fora do escopo (estimativa do registro de decisão, não exibida no site) |
| A051 | 0002:18 | "Os dados do mapa interativo (29 kB comprimidos)" | `site/dist/mapa/dados.json`: 30.228 bytes comprimido | build de `14/12/2026` | nenhum | corrigida (30 kB) |
| A052 | 0002:19 | "a camada de conjuntos elétricos (27 kB, só quando pedida)" | `site/dist/mapa/conjuntos.json`: 27.521 bytes comprimido | build de `14/12/2026` | nenhum | sem teste |
| A053 | 0003:17-18 | "O pipeline do estado inteiro leva cerca de 3 minutos e 3 GB de memória." | nenhum registro | — | nenhum | verificada (medido em `14/12/2026`: 161 a 198 s e 2,9 GB) |
| A054 | 0004:7-8 | "no máximo 90 kB de JavaScript comprimido" | SC | — | SC (mesmo teste de A014) | verificada |
| A055 | 0004:15 | "suavização de 0,6 s" | `site/src/historia/cliente/mapa_da_historia.ts` `SUAVIZACAO_DA_ROLAGEM` = 0,6 | — | nenhum | sem teste |
| A056 | 0004:21 | "a menos de 12% de uma tela do centro de um passo" | `mapa_da_historia.ts` `DISTANCIA_MAXIMA_DO_SNAP_EM_TELAS` = 0,12 | — | nenhum | sem teste |
| A057 | 0004:25 | "opacidade de no mínimo 55%" | `mapa_da_historia.ts` `OPACIDADE_FORA_DO_DESTAQUE` = 0,55 | — | `site/tests/navegador.test.ts` "em cada passo e no meio das transições, nenhum município fica sem cor" (não fixa 55%) | sem teste |
| A058 | 0004:47-48 | "Página inicial com 83 kB comprimidos e desempenho Lighthouse 96" | 84.070 bytes; Lighthouse sem relatório | — | SC (≤ 90 kB) | corrigida (84 kB; o Lighthouse 96 saiu) |
| A059 | 0005:13 | "o trecho 0,24 a 0,98 da escala, em seis faixas" | `site/src/mapa/cores.ts` `TRECHO_DO_MAPA`; `QUANTIDADE_DE_FAIXAS` = 6 | — | SC "as cores declaradas no HTML são as da escala do mapa" | verificada |
| A060 | 0005:14-15 | "o extremo claro da escala (#f8fb9a)" | `cores.ts` `COR_DA_LUZ` = Inferno(0,985) | — | nenhum | sem teste |
| A061 | 0005:43 | "Todo texto passa de 4,5:1 nos três fundos." | `docs/acessibilidade-das-cores.md` (menor contraste de texto: 7,09) | — | `site/tests/acessibilidade.test.ts` (axe confere contraste) | verificada |
| A062 | 0005:43-44 | "A faixa mais clara do mapa fica a 1,6:1 do fundo escuro" | contraste WCAG sobre #02020c: #520e6d (faixa mais escura) = 1,62; #f5f992 (mais clara) = 18,5 | — | `site/tests/acessibilidade_das_cores.test.ts` (não fixa o valor) | corrigida ("mais escura") |
| A063 | 0006:10-11 | "Corpo de 17 a 18 px e coluna de cerca de 41 rem (de 60 a 75 caracteres por linha)" | CSS do site (não conferido) | — | nenhum | sem teste |
| A064 | 0007:3-4 | "A estação do INMET mais próxima de Toledo (A820) ficou sem medir chuva e rajada em 277 dias de 2020 a 2025." | `toledo.json` `clima.dias_sem_dado_so_com_a_estacao_mais_proxima` = 277 | 2020–2025 | nenhum (NP não lê esta linha) | corrigida (277) |
| A065 | 0007:9 | "Dia sem medição suficiente (menos de 18 horas)" | `D/metadados.json` `minimo_de_horas_medidas_por_dia` = 18 | — | nenhum | sem teste |
| A066 | 0007:11 | "regra revista em `14/12/2026`, depois da auditoria dos dados" | `docs/auditoria-dados.md`:7 | — | nenhum | sem teste |
| A067 | 0007:14 | "até 3 estações a até 100 km (configurável)" | `D/metadados.json` `escolha_de_estacoes` | — | nenhum | sem teste |
| A068 | 0007:18-19 | "nove combinações de limiares (chuva de 30, 40 e 50 mm; rajada de 50, 60 e 70 `km/h`)" | `D/clima_do_estado.json` `sensibilidade` | 2020–2025 | NP "a faixa da análise de sensibilidade citada no registro de decisão bate com os dados" (indireto) | verificada |
| A069 | 0007:21 | "Em Toledo os dias sem dado passam de 277 para 274" | `toledo.json` (277; 274) | 2020–2025 | NP (mesmo teste de A007) | verificada |
| A070 | 0007:21-22 | "a segunda estação (A825) raramente mede rajada, e por isso quase nunca serve de reserva" | `toledo.json` `estacoes_meteorologicas[A825].dias_usados` = 3 (o motivo, "raramente mede rajada", não está nos dados processados) | `01/01/2020` a `30/09/2026` | nenhum | sem teste (o motivo é sem fonte) |
| A071 | 0007:23-24 | "os dias sem dado caíam de 213 para 30" | `docs/auditoria-dados.md`:115-116 (regra e período anteriores) | até `30/09/2026` | nenhum | histórica (número da auditoria de `14/12/2026`, manhã; não exibido no site; nota no topo da auditoria) |
| A072 | 0007:25-26 | "um dia de clima severo tem de 2,4 a 3,3 vezes as interrupções de um dia de tempo bom" | `D/clima_do_estado.json` `sensibilidade[].razao_ajustada` (2,4444 a 3,3279) | 2020–2025 | NP (mesmo teste de A068) | verificada (o texto não diz que é o estado; vem logo depois de Toledo, cuja faixa é 2,7 a 4,3) |
| A073 | 0007:26-27 | "e de 77% a 92% das interrupções começam em dias de tempo bom" | `percentual_em_tempo_bom` (76,8 a 92,4) | 2020–2025 | NP (idem) | verificada (idem; e é % das interrupções em dias com medição) |
| A074 | 0007:27-28 | "Os números cobrem 2020 a 2025; 2026 fica fora" | `D/clima_do_estado.json` `periodo` | 2020–2025 | SC "as páginas de clima dizem que 2026 fica fora da comparação" | verificada |

## Guia de desenvolvimento e relatório de cores

| ID | Onde | Texto | Dado | Período | Teste | Status |
|---|---|---|---|---|---|---|
| A075 | `DESENVOLVIMENTO.md`:16-18 | "baixa os arquivos para `data/raw` (alguns GB)"; "cerca de 3 minutos"; "baixa 2 GB; muda uma vez por ano" | nenhum registro | — | nenhum | verificada (brutos 4,5 GB; processamento de 161 a 198 s) |
| A076 | `DESENVOLVIMENTO.md`:21 e 104-105 | "falha abaixo de 90% de cobertura" | `pyproject.toml` `fail_under = 90` | — | pytest-cov | verificada |
| A077 | `DESENVOLVIMENTO.md`:53-54 | "computador (1440 x 900) e de celular (390 x 844)" | `site/tests/regressao.test.ts` `TELAS` | — | nenhum | sem teste |
| A078 | `DESENVOLVIMENTO.md`:81 | "são arquivos JSON (cerca de 14 MB)" | `du -sh data/processed` = 14 MB | `14/12/2026` | nenhum | sem teste |
| A079 | `DESENVOLVIMENTO.md`:104 | "toda madrugada (03:23 em Brasília)" | `integracao-continua.yml` `cron: "23 6 * * *"` (06:23 UTC) | — | nenhum | sem teste |
| A080 | `DESENVOLVIMENTO.md`:114 | "O pipeline só baixa dos domínios das quatro fontes" | `src/caiualuz/download/cliente_http.py` `DOMINIOS_PERMITIDOS` (4 domínios) | — | nenhum | sem teste |
| A081 | `DESENVOLVIMENTO.md`:122 | "roda toda segunda-feira" | `atualizar-dados.yml` `cron: "0 9 * * 1"` | — | nenhum | sem teste |
| A082 | `acessibilidade-das-cores.md`:8 | "A faixa mais clara do mapa fica a 1,6:1 do fundo escuro, abaixo de 3:1." | contraste de #520e6d (faixa mais escura) sobre #02020c = 1,62 | — | `site/tests/acessibilidade_das_cores.test.ts` (não fixa o valor) | corrigida ("mais escura") |
| A083 | `acessibilidade-das-cores.md`:15-45 | tabelas de contraste e de daltonismo | gerado por `site/scripts/relatorio_de_cores.ts`; conferido o contraste das 6 faixas sobre #02020c (1,62 bate) | — | nenhum compara a tabela | sem teste |

## Auditoria dos dados (`docs/auditoria-dados.md`)

| ID | Onde | Texto | Dado | Período | Teste | Status |
|---|---|---|---|---|---|---|
| A084 | :7-8 | "Data da auditoria: `14/12/2026.` Período dos dados: `01/01/2020` a `30/09/2026.`" | `D/mapa.json` `ultimo_dia_com_interrupcoes` = 2026-09-30 | — | TDP `test_ano_parcial_esta_marcado_no_mapa` | verificada |
| A085 | :14 | "Junho de 2025 da Copel e agosto de 2022 da COCEL não estão nos arquivos" | `D/distribuidoras.json` `meses_sem_interrupcoes_no_arquivo` | — | SC (mesmo teste de A018) | verificada |
| A086 | :15 | "81% de 2020 e 7% de 2025 viravam 'Não classificada'" | só a tabela da linha 183 | 2020, 2025 | nenhum | histórica (número da auditoria de `14/12/2026`, manhã; não exibido no site; nota no topo da auditoria) |
| A087 | :18 | "Conjuntos criados em 2022 deixam 59 municípios com 2020–2021 vazios ou truncados" | nenhum; a seção 7 (linha 204) diz 62 e 61 | — | nenhum | histórica (número da auditoria de `14/12/2026`, manhã; não exibido no site; nota no topo da auditoria) |
| A088 | :18 e 210-213 | "66 páginas avisam quais conjuntos começam depois de 2020" | `D/municipios/`*.json (66) | — | SC (2 municípios) | sem teste |
| A089 | :22 | "218 interrupções de 2026 com mais de 30 dias, uma terminando em 2031" | `interrupcoes.por_faixa_de_duracao` só tem "Mais de 24 horas" | 2026 | nenhum | histórica (recontagem em `14/12/2026`: 222 linhas com mais de 30 dias no arquivo bruto das 5 distribuidoras, inclusive conjuntos fora do PR; uma termina em 2031) |
| A090 | :30-31 e 37-39 | "1.405.278 linhas brutas ... 702.596 distintas"; "de 23 a 606 linhas repetidas"; "uns 5% por ano" | dados brutos, não versionados | 2020–2026 | nenhum | histórica (número da auditoria de `14/12/2026`, manhã; não exibido no site; nota no topo da auditoria) |
| A091 | :61-62 | "maio tem 50.987 interrupções e julho 50.695" | `data/processed` não tem contagem mensal | 2025 | nenhum | histórica (número da auditoria de `14/12/2026`, manhã; não exibido no site; nota no topo da auditoria) |
| A092 | :74-76 | "faltam cerca de 37 a 39 mil interrupções da Copel em 2025. Com elas, 2025 seria o ano com mais interrupções de 2020–2025." | estimativa; `D/distribuidoras.json`: 2025 = 524.163, 2023 = 548.086 (a conta é coerente) | 2025 | nenhum | histórica (número da auditoria de `14/12/2026`, manhã; não exibido no site; nota no topo da auditoria) |
| A093 | :76-77 | "O DEC, o FEC, o ranking e os 35 conjuntos acima do limite não são afetados" | `D/ranking_de_conjuntos.json` (35) | 2025 | NP (35) | verificada |
| A094 | :90-97 | "37% maior"; "12% menos (17,3 e 15,2 milhões)"; "erro de 0% a 4%"; "9% a 27%"; "cerca de 10%"; "mediana ... cai para 1"; "dobram" | dados brutos | jan–set 2025 e 2026 | nenhum | histórica (número da auditoria de `14/12/2026`, manhã; não exibido no site; nota no topo da auditoria) |
| A095 | :102-104 | "Em Toledo, a razão ... foi de 3,53 para 3,61; a faixa da sensibilidade, de 2,6–3,6 para 2,6–3,7 vezes" | hoje: Toledo 3,6856 (3,7) e faixa de Toledo 2,7–4,3; a faixa do estado é 2,4–3,3, com cada conjunto comparado a ele mesmo | 2020–2025 | nenhum | corrigida (a faixa é a do estado; nota no topo da auditoria) |
| A096 | :113-114 | "20 de 20 iguais ... No período inteiro (2.465 dias), nenhuma discordância." | `01/01/2020` a `30/09/2026` = 2.465 dias (bate); conferência não versionada | até `30/09/2026` | nenhum | histórica (número da auditoria de `14/12/2026`, manhã; não exibido no site; nota no topo da auditoria) |
| A097 | :115-116 | "141 dias de clima severo, 2.294 de tempo bom e 30 sem dado; só com a A820, 213 dias sem dado (172 em 2024)" | hoje (2020–2025, regra nova): 121, 1.767, 274 e 277 | até `30/09/2026`, regra antiga | nenhum | histórica (número da auditoria de `14/12/2026`, manhã; não exibido no site; nota no topo da auditoria) |
| A098 | :117 | "A820 a 30,8 km e A825 a 93,9 km do centro do município" | `toledo.json` `estacoes_meteorologicas[].distancia_em_quilometros` = 31 e 94 | — | TP `test_pagina_do_municipio_lista_as_estacoes_usadas_com_distancia` (fixture) | sem teste |
| A099 | :118-120 | "razão de 3,59 contra 3,53, e 81% contra 82%" | histórico | até `30/09/2026` | nenhum | histórica (número da auditoria de `14/12/2026`, manhã; não exibido no site; nota no topo da auditoria) |
| A100 | :121-122 | "180 de 183 eram 'tempo bom' sem nenhuma medição de rajada" | histórico | — | nenhum | histórica (número da auditoria de `14/12/2026`, manhã; não exibido no site; nota no topo da auditoria) |
| A101 | :125-129 | "os dias sem dado foram de 30 para 274 ... clima severo ficaram em 123 ... de 3,61 para 3,73 (3,7287) ... de 82,1% para 79,6%" | hoje: 274; 121; 3,6856; 79,85% | 2020–2025 | nenhum | histórica (valores da manhã de `14/12`; nota no topo da auditoria aponta os atuais; 3,74 corrigido para 3,73) |
| A102 | :131-132 | "No estado, a razão foi de 3,41 para 3,46 e o percentual em tempo bom da sensibilidade passou de 78%–93% para 77%–92%" | `D/clima_do_estado.json`: razão em uso 3,4206 com tudo somado e 3,1182 com cada conjunto comparado a ele mesmo; faixa 77,1–92,5 | 2020–2025 | NP (faixa) | histórica (idem A101) |
| A103 | :132-133 | "Municípios com mais de 500 dias sem dado: de 48 para 80" | `D/municipios/`*.json: 80 com mais de 500 dias sem dado | 2020–2025 | nenhum | sem teste (80 bate; 48 é histórico) |
| A104 | :136-137 | "Toledo aparecia com 81,2% num lugar e 82,2% no outro; Primeiro de Maio, com 16% e 88%" | histórico | — | nenhum | histórica (número da auditoria de `14/12/2026`, manhã; não exibido no site; nota no topo da auditoria) |
| A105 | :152-155 | DEC e FEC oficiais de 2024: 15928 = 5,97 e 3,76; 15968 = 6,56 e 4,18 | `toledo.json` `conjuntos[].indicadores_por_ano[2024]` | 2024 | nenhum | sem teste |
| A106 | :153 e 155 | DEC e FEC oficiais "2025 (11 meses)": 6,`36/4`,58 e 5,`99/4`,59; e os valores recalculados da tabela | hoje 2025 está completo (6,`79/4`,88 e 6,`45/4`,99); recálculo não versionado | jan–nov 2025 | nenhum | histórica (número da auditoria de `14/12/2026`, manhã; não exibido no site; nota no topo da auditoria) |
| A107 | :157 | "Nenhuma diferença passa de 1%." | 15968, 2024: 6,49 × 6,56 = 1,07% | 2024 | nenhum | corrigida ("1,1%") |
| A108 | :157-158 | "Com os expurgos, o DEC seria de 13 a 15 horas" | nenhum | — | nenhum | histórica (número da auditoria de `14/12/2026`, manhã; não exibido no site; nota no topo da auditoria) |
| A109 | :161-163 | "399 municípios ... 5 distribuidoras escolhidas, 167 conjuntos no ranking de 2025, 35 acima do limite de DEC" | `D/metadados.json`; `D/ranking_de_conjuntos.json` | 2025 | NP (399, 5, 35); SC (167 fixo no teste) | verificada |
| A110 | :163-164 | "Toledo com DEC 6,79 h e limite 7,00 h, e 3.458.029 interrupções de 2020 a `30/09/2026`" | `toledo.json` conjunto 15928, 2025; soma de `D/distribuidoras.json` `interrupcoes_por_ano` 2020–2026 = 3.458.029 | 2025; 2020 a `30/09/2026` | nenhum | sem teste (só o conjunto Toledo; Concordia, o principal, tem 6,45 h) |
| A111 | :166-167 | "`numeros_publicados`.`test.ts` compara os números escritos no README e nos registros de decisão com os dados processados" | o teste cobre 4 afirmações (A001, A007, A069, A072-A073) | — | — | corrigida ("parte dos números") |
| A112 | :181-188 | tabela "Não classificada" antes e depois | histórico | 2020–2025 | nenhum | histórica (número da auditoria de `14/12/2026`, manhã; não exibido no site; nota no topo da auditoria) |
| A113 | :204-208 | "62 municípios ... Em 61 deles ... a partir de 2021, 2022 ou 2023 (a Copel criou ou redividiu conjuntos em 2022). O caso restante (Ventania)" | dados: todos os conjuntos novos começam em 2022; o ato da distribuidora não está nos dados | — | nenhum | corrigida (a partir de 2022) |
| A114 | :211-213 | "São 66 páginas: as 61 com queda e outras 5" | 66 bate; 61 e 5 sem dado versionado | — | nenhum | histórica (número da auditoria de `14/12/2026`, manhã; não exibido no site; nota no topo da auditoria) |
| A115 | :225 | "Como 94% dos dias com medição são de tempo bom" | estado: 321.242 ÷ (321.242 + 12.450) = 96,3%; Toledo: 93,6% | 2020–2025 | nenhum | corrigida (96% no estado, 94% em Toledo) |
| A116 | :228 | "'Tempo bom' inclui dias com até 49 mm de chuva ou rajada de 59 `km/h.`" | limiares 50 mm e 60 `km/h`, exclusivos | — | nenhum | corrigida ("menos de 50 mm e rajada abaixo de 60 `km/h`") |

## Site: página inicial

| ID | Onde | Texto | Dado | Período | Teste | Status |
|---|---|---|---|---|---|---|
| A117 | `components/historia/AberturaDaHistoria.astro` (subtítulo) | "Quantas vezes e por quanto tempo falta energia nos {`quantidade_de_municipios`} [399] municípios do Paraná, com dados públicos da ANEEL, do INMET e do IBGE." | `D/metadados.json` `quantidade_de_municipios` | — | SC "o SVG da página inicial tem todos os municípios do estado, uma vez cada" | verificada |
| A118 | `components/historia/NumeroDoEstado.astro`:33-36 | "De {primeiroAno} a {ultimoAno} [2020 a 2025], os arquivos da ANEEL registram `{total}` [2.931.931] interrupções de energia" | soma de `D/distribuidoras.json` `interrupcoes_por_ano[].quantidade` com ano < 2026 | 2020–2025 | SC "o número da abertura soma só os anos completos do formato antigo" | verificada |
| A119 | `NumeroDoEstado.astro`:38-39 | "interrupções de energia de 3 minutos ou mais nos {quantidadeDeConjuntos} [194] conjuntos elétricos que atendem o Paraná" | soma de `D/distribuidoras.json` `distribuidoras[].quantidade_de_conjuntos` (178 + 2 + 5 + 8 + 1) | 2020–2025 | nenhum | sem teste (são só os conjuntos das 5 distribuidoras do recorte, inclusive extintos) |
| A120 | `NumeroDoEstado.astro`:39-40 | "ela pode atingir uma casa ou milhares" | `data/processed` não traz unidades atingidas por interrupção | — | nenhum | verificada (arquivo de 2026: de 1 a 9.210 unidades por interrupção) |
| A121 | `NumeroDoEstado.astro`:45-47 | "Em `{ano}`, até {ultimoDia}, os arquivos registram `{quantidade}` interrupções, que ficam fora da soma" [2026, `30/09/2026`, 526.098] | `D/distribuidoras.json` `interrupcoes_por_ano[2026]`; `D/mapa.json` `ultimo_dia_com_interrupcoes` | `01/01` a `30/09/2026` | nenhum confere o número | sem teste |
| A122 | `dados/meses_sem_dados.ts`:177 | "Os arquivos da ANEEL não trazem interrupções {da distribuidora em mês de ano}; {os totais desses anos não incluem esses meses}." [Cocel, agosto de 2022; Copel Distribuição, junho de 2025] | `D/distribuidoras.json` `meses_sem_interrupcoes_no_arquivo` | 2022, 2025 | SC (mesmo teste de A018); `site/tests/meses_sem_dados.test.ts` | verificada |
| A123 | `components/historia/MapaDaHistoria.astro`:142 | "`{municipios.length}` [399] municípios, uma rede" | `D/mapa.json` `municipios` | — | SC "o mapa da história tem todos os municípios, colorido, e os conjuntos acima do limite" | verificada |
| A124 | `MapaDaHistoria.astro`:144-145 e 84-86 | "pintado pelo número de interrupções para cada mil unidades consumidoras em `{ano}` [2025]: quanto mais claro, mais interrupções" | `D/mapa.json` `municipios[].indicadores_por_ano[].interrupcoes_por_mil_unidades_consumidoras` | 2025 | SC "a cor de cada município bate com o valor dele no arquivo do pipeline" | verificada |
| A125 | `MapaDaHistoria.astro`:156-163 | "`{acima}` [35] dos `{total}` [167] conjuntos acima do limite ... Em `{ano}` [2025], o DEC apurado ficou acima do limite em `{acima}` dos `{total}` conjuntos" | `D/ranking_de_conjuntos.json`: `razao_de_dec` > 1; `conjuntos`; `ano_de_referencia` | 2025 | SC (mesmo teste de A123; o 167 está fixo no teste) | verificada |
| A126 | `MapaDaHistoria.astro`:126-129 | legenda "menos de 90", "90 a 115", ..., "200 ou mais" | limites de `site/dist/mapa/dados.json`, derivados de `D/mapa.json` | 2020–2026 | SC (mesmo teste de A040) | verificada |
| A127 | `MapaDaHistoria.astro`:172 e 178-179 | "De {primeiroAno} a {ultimoAno}" [2020 a 2026]; "Em {2026}, a ANEEL passou a disponibilizar as interrupções num arquivo de formato novo" | `D/mapa.json` `anos` | 2020–2026 | `site/tests/anos_parciais.test.ts` "2026 é o primeiro ano do formato novo das interrupções" | verificada |
| A128 | `historia/municipio_da_historia.ts`:77-79 | "`{parcela}` das interrupções registradas no município desde 2026" | `D/municipios/`<m>.json `conjuntos[].parcela_das_interrupcoes` | desde 2026 | SC "a parcela de cada conjunto diz desde quando é contada, na página e na história do município" | corrigida (o texto passou a dizer "desde 2026") |
| A129 | `passos_do_municipio.ts`:24 e 77; `historia/municipio_da_historia.ts`:80-85 | "DEC e FEC em `{ano}`"; "DEC `{dec}` h para limite de `{limite}` h"; "FEC `{fec}` para limite de `{limite}`" | `conjuntos[].indicadores_por_ano[ano_de_referencia]` | 2025 | nenhum | sem teste |
| A130 | `municipio_da_historia.ts`:58-62 | lista "Interrupções por mil unidades consumidoras" ano a ano | `indicadores_do_mapa[].interrupcoes_por_mil_unidades_consumidoras` | 2020–2026 (2026 marcado) | `site/tests/anos_parciais.test.ts` (só a marcação) | sem teste |
| A131 | `passos_do_municipio.ts`:58-60 | "{Dias de clima severo} (`{dias}` dias)"; "Interrupções não programadas iniciadas por dia, de `{periodo}`." | `clima.resumo[].dias`, `interrupcoes_por_dia`; `clima.periodo` | 2020–2025 | nenhum | sem teste |
| A132 | `passos_do_municipio.ts`:64 | "`{percentual}` das interrupções em dias com medição começaram em dias de tempo bom." | `calcularParcelaEmTempoBom(clima.resumo)` | 2020–2025 | `site/tests/percentual_em_tempo_bom.test.ts` (função) | sem teste (o dado da história não é conferido) |
| A133 | `passos_do_municipio.ts`:70 | "Estações do INMET usadas: {`nome/UF` (código, a N km)}. Em {diasSemDado} dias nenhuma delas mediu." | `estacoes_meteorologicas[]`; `clima.resumo[sem_dado_meteorologico].dias` | 2020–2025 | nenhum | sem teste |
| A134 | `components/historia/ClimaDoEstadoNaInicial.astro`:48 | título "No Paraná, a maior parte das interrupções começou em dias de tempo bom" | `D/clima_do_estado.json` `sensibilidade[limiares_em_uso].percentual_em_tempo_bom` = 88,4 | 2020–2025 (não citado no título) | nenhum | sem teste (o título omite "não programadas", "em dias com medição" e o período) |
| A135 | `ClimaDoEstadoNaInicial.astro`:59-64 | "rajada de vento de {60} `km/h` ou mais, ou chuva de {50} mm ou mais ... Período de {`01/01/2020`} a {`31/12/2025`}, {194} conjuntos elétricos, só interrupções não programadas." | `D/metadados.json` `limiares_de_clima`; `D/clima_do_estado.json` `periodo`, `quantidade_de_conjuntos` | 2020–2025 | SC "as páginas de clima dizem que 2026 fica fora da comparação" | verificada |
| A136 | `ClimaDoEstadoNaInicial.astro` (gráfico) | "Interrupções não programadas iniciadas por dia, em cada conjunto elétrico": 23,0 e 6,8 | `sensibilidade[em uso].interrupcoes_por_dia_em_clima_severo` (22,95) e `_em_tempo_bom` (6,76) | 2020–2025 | nenhum | sem teste |
| A137 | `ClimaDoEstadoNaInicial.astro`:101-110 | "{88%} das interrupções não programadas em dias com medição começaram em dias de tempo bom" | `sensibilidade[em uso].percentual_em_tempo_bom` = 88,3659 | 2020–2025 | nenhum | sem teste |
| A138 | `ClimaDoEstadoNaInicial.astro`:119-124 | "até {3} estações a até {100} km. Em {30.910} dias de conjunto nenhuma estação mediu" | `D/metadados.json` `escolha_de_estacoes`; `sensibilidade[em uso].dias_sem_dado` | 2020–2025 | nenhum | sem teste |
| A139 | `pages/index.astro`:121-126 | "`{nome}`: `{n}` conjuntos com dados entre {`primeiro_ano`} e {último ano do mapa}." [Copel Distribuição: 178; Cocel: 2; Energisa Sul-Sudeste: 5; CPFL Santa Cruz: 8; Pacto Energia PR: 1; entre 2020 e 2026] | `D/distribuidoras.json` `distribuidoras[].quantidade_de_conjuntos`; `D/metadados.json` `primeiro_ano` | 2020–2026 | SC "a quantidade de conjuntos de cada distribuidora diz o período dos dados" | corrigida ("desde 2020" podia ser lido como data de criação dos conjuntos) |
| A140 | `index.astro`:133-134 | "O ranking traz os {167} conjuntos com o ano de {2025} completo." | `D/ranking_de_conjuntos.json` | 2025 | SC (167 fixo no teste de A123) | verificada |
| A141 | `index.astro`:161-163 | "Em {2025}, o último ano completo, eram {35} dos {167} conjuntos." | idem | 2025 | nenhum nesta frase | sem teste |
| A142 | `index.astro`:175-180 | tabela "Conjuntos com limite / Acima do limite de DEC / de FEC" [2020: 165, 33, 29 ... 2026 (ano parcial): 167, 15, 11] | `D/distribuidoras.json` `conjuntos_acima_do_limite_por_ano` | 2020–2026 | SC "nenhuma figura ou tabela mostra 2026 ao lado de outros anos sem o aviso de ano parcial" (só o aviso) | sem teste |
| A143 | `index.astro`:187-209 | compensações por ano [2020: R$ 25.325.438,72 e 3.059.505 ... 2026 (ano parcial, 10 meses): R$ 65.482.811,22 e 1.415.409] | `D/distribuidoras.json` `compensacoes_por_ano` | 2020–2026 | SC (só o aviso de 2026) | sem teste (o aviso de que os tipos de compensação mudam entre os anos está junto ao gráfico, com teste em SC) |
| A144 | `index.astro`:214-256 | autos de infração [7 autos; ex.: COPEL-DIS `0028/2024-SFT`, multa de R$ 6.386.918,81, valor após recursos "não informado"] | `D/distribuidoras.json` `autos_de_infracao` | 2020–2026 | TDP `test_autos_de_infracao_nao_se_repetem` (só unicidade) | sem teste |
| A145 | `index.astro`:215-217 | "contra as distribuidoras que atuam somente no Paraná" | `config/projeto.toml` (COPEL-DIS, COCEL, PACTO ENERGIA PR) | — | nenhum | sem teste |
| A146 | `components/MapaInterativo.astro`; `mapa/descricao.ts`:41 | "`{nome}`: `{valor}`. Interrupções, por mil unidades consumidoras, em `{ano}`."; tabela "Valores de `{ano}`" | `D/mapa.json` `municipios[].indicadores_por_ano[].interrupcoes_por_mil_unidades_consumidoras` | 2020–2026 | SC "cada município tem rótulo para leitor de tela com o nome e o valor"; SC "a tabela abaixo do mapa tem uma linha por município" | verificada |
| A147 | `MapaInterativo.astro`; `mapa/indicadores.ts`:39-49 | "Tempo para a luz voltar, mediana das interrupções não programadas"; "Quedas em tempo bom, % das interrupções não programadas" | `indicadores_por_ano[].mediana_de_restabelecimento_em_minutos`, `percentual_em_tempo_bom` | 2020–2026 | nenhum | sem teste (o mapa mostra % em tempo bom de 2026, ano que a análise de clima exclui) |
| A148 | `MapaInterativo.astro` (nota) | "O contorno dos conjuntos elétricos é o de {`31/12/2025`}" | `config/projeto.toml` `bases_geograficas.data_base` | — | nenhum | sem teste |
| A149 | `pages/index.astro`:102-103 | "toque em qualquer um dos {399} municípios" | `D/metadados.json` | — | SC (mesmo teste de A117) | verificada |

## Site: página do município (exemplo: Toledo)

| ID | Onde | Texto | Dado | Período | Teste | Status |
|---|---|---|---|---|---|---|
| A150 | `pages/municipio/[endereco].astro`:185 | "`{nome}` tinha `{populacao}` [150.470] habitantes no Censo de 2022." | `D/municipios/toledo.json` `municipio.populacao` | 2022 | TP `test_pagina_do_municipio_tem_populacao_conjuntos_e_interrupcoes` (fixture) | sem teste (e sem a fonte do IBGE ao lado) |
| A151 | `[endereco].astro`:189-192 | "Esta página usa os `{n}` [2] conjuntos que concentram a maior parte das interrupções registradas em `{nome}`." | `conjuntos` (46,78% + 40,16% = 86,9%) | desde 2026 (não citado) | nenhum | sem teste |
| A152 | `[endereco].astro`:209-213 | "Neste conjunto estão `{parcela}` [47%; 40%] das interrupções registradas em `{nome}` desde 2026 ... Código `{codigo}` [15968; 15928] na ANEEL. Municípios com unidades consumidoras neste conjunto: `{lista}`." | `conjuntos[].parcela_das_interrupcoes`, `codigo_do_conjunto`, `municipios_atendidos` | 2026 | TDP `test_conjuntos_de_cada_municipio_nao_se_repetem_e_existem_no_mapa` (só existência) | sem teste (a lista de municípios não cita a fonte "Indicadores de qualidade por município") |
| A153 | `[endereco].astro`:218-231 | "DEC em `{ano}` `{dec}` h, limite de `{limite}` h (`{razao}` do limite)"; "FEC em `{ano}` `{fec}`, limite de `{limite}` interrupções (`{razao}` do limite)" [Concordia: 6,45 h, 7,00 h, 92%; 4,99, 6,00, 83%. Toledo: 6,79 h, 7,00 h, 97%; 4,88, 6,00, 81%] | `conjuntos[].indicadores_por_ano[2025]`: `dec`, `limite_de_dec`, `razao_de_dec`, `fec`, `limite_de_fec`, `razao_de_fec` | 2025 | nenhum | sem teste |
| A154 | `[endereco].astro`:234-240 | "Consumidores em `{ano}` `{consumidores}`; `{posicao}`º de {167} no ranking" [40.297, 56º; 39.733, 38º] | `indicadores_por_ano[2025].consumidores`; `D/ranking_de_conjuntos.json` `posicao` | 2025 | nenhum | sem teste |
| A155 | `[endereco].astro`:246-282 | gráficos e tabela de DEC e FEC por ano, com meses e consumidores [2026 com 9 meses] | `conjuntos[].indicadores_por_ano` | 2020–2026 | SC (aviso de ano parcial) | sem teste (valores) |
| A156 | `[endereco].astro`:284-311 | compensações do conjunto por ano [Concordia 2020: R$ 49.031,97 e 7.472 ...] | `conjuntos[].compensacoes_por_ano` | 2020–2026 | nenhum | sem teste (o aviso dos tipos de compensação está junto à tabela, com teste em SC) |
| A157 | `[endereco].astro`:326-355 | interrupções por ano (total, não programadas, programadas, unidades atingidas, mediana) [2020: 5.037 ... 2026: 8.416] | `interrupcoes.por_ano` | 2020 a `30/09/2026` | SC "os gráficos de interrupções por ano marcam 2026 como formato novo da ANEEL" (só o aviso) | sem teste (valores) |
| A158 | `[endereco].astro`:358-372 | mediana de restabelecimento por ano [2020: 1 h 56 min ... 2026: 2 h 53 min] | `interrupcoes.por_ano[].mediana_de_restabelecimento_em_minutos` | 2020–2026 | nenhum | sem teste |
| A159 | `[endereco].astro`:360-362 | "e um único deles muda a média de um ano inteiro" | nenhum dado mostra o efeito | — | nenhum | corrigida (reescrita sem afirmação de fato) |
| A160 | `[endereco].astro`:374-381 | "Duração das interrupções em `{ano}`" [Até 1 hora 1.112 (15%) ... Mais de 24 horas 219 (3%)] | `interrupcoes.por_faixa_de_duracao` (2025) | 2025 | nenhum | sem teste (o aviso de junho de 2025 está junto ao gráfico, com teste em SC) |
| A161 | `[endereco].astro`:383-393 | "Causa registrada das interrupções em `{ano}`" [Meio ambiente 3.944 (52%) ... Não classificada 4 (0%)] | `interrupcoes.por_causa` (2025; soma 7.520) | 2025 | nenhum | sem teste (idem) |
| A162 | `components/ClimaDoMunicipio.astro`:78-84 | "As interrupções não programadas de {`01/01/2020`} a {`31/12/2025`} ... rajada de vento de {60} `km/h` ou mais, ou chuva de {50} mm ou mais" | `clima.periodo`; `D/metadados.json` `limiares_de_clima` | 2020–2025 | SC (mesmo teste de A135) | verificada |
| A163 | `ClimaDoMunicipio.astro`:88-99 | "Em dias de clima severo {52,4} interrupções iniciadas por dia, em {121} dias"; "Em dias de tempo bom {14,2} ... em {1.767} dias" | `clima.resumo[].interrupcoes_por_dia`, `dias` | 2020–2025 | nenhum (AR confere só razão e percentual) | sem teste |
| A164 | `ClimaDoMunicipio.astro`:102-104 | "Começaram em tempo bom {80%} das interrupções não programadas em dias com medição" | `calcularParcelaEmTempoBom(clima.resumo)` = 79,85 (= `sensibilidade[em uso].percentual_em_tempo_bom`) | 2020–2025 | AR "na página de Toledo, a razão e o percentual em tempo bom aparecem com um só arredondamento" | verificada |
| A165 | `ClimaDoMunicipio.astro`:107-110 | "Dias sem dado meteorológico {274} fora das duas categorias, com {4.914} interrupções" | `clima.resumo[sem_dado_meteorologico]` | 2020–2025 | nenhum nesta página | sem teste |
| A166 | `ClimaDoMunicipio.astro`:122-126 | "{estação}/{UF} ({código}), a cerca de `{km}` km: usada em {`dias_usados`} dias." [A820, 31 km, 1.885 dias; A825, 94 km, 3 dias] | `estacoes_meteorologicas[].distancia_em_quilometros`, `dias_usados` | o campo cobre `01/01/2020` a `30/09/2026` (`src/caiualuz/pipeline.py`:343 usa os dias sem recorte), mas a seção é de 2020–2025 | nenhum | corrigida (dias recortados em `31/12/2025`; teste `test_dias_usados_de_cada_estacao_somam`... e `numeros_exibidos`) |
| A167 | `ClimaDoMunicipio.astro`:131-135 | "Só com a estação mais próxima, {277} dias ficariam sem dado. Com as demais estações, ficaram {274}." | `clima.dias_sem_dado_so_com_a_estacao_mais_proxima`; `clima.resumo[sem_dado]` | 2020–2025 | nenhum nesta página | sem teste |
| A168 | `ClimaDoMunicipio.astro`:138-196 | gráficos: interrupções por dia (52,4; 14,2; 17,9), medianas (4 h 28 min; 2 h 13 min; 2 h 18 min), totais (6.338 em 121 dias; 25.113 em 1.767; 4.914 em 274); tabela por ano | `clima.resumo`; `clima.resumo_por_ano` | 2020–2025; a tabela por ano vai até `30/09/2026` | SC (aviso de 2026 na tabela) | sem teste (na tabela, 2026 aparece marcado como fora da análise de clima, com teste em SC) |
| A169 | `ClimaDoMunicipio.astro`:198-227 | "Os dias com mais interrupções iniciadas" `[14/10/2021`: 282, clima severo, 59,6 mm, 91 `km/h`, A820 ...] | `clima.dias_com_mais_interrupcoes` | 2020–2025 | nenhum | sem teste |
| A170 | `ClimaDoMunicipio.astro`:229-235; `components/TabelaDeSensibilidade.astro` | tabela "E com outros limiares?" [2,8 vezes, 65% ... 50 (em uso)/60: 3,7 vezes, 80% ... 4,3 vezes, 85%] | `clima.sensibilidade` | 2020–2025 | AR (só a linha em uso) | verificada (linha em uso); demais linhas sem teste |

## Site: clima, ranking e metodologia

| ID | Onde | Texto | Dado | Período | Teste | Status |
|---|---|---|---|---|---|---|
| A171 | `pages/clima.astro`:69-73 | "rajada de vento de {60} `km/h` ou mais, ou chuva acumulada de {50} mm ou mais. Dias com menos de {18} horas com chuva e rajada medidas" | `D/metadados.json` `limiares_de_clima` | — | nenhum | sem teste |
| A172 | `clima.astro`:84-87 | "Período de {`01/01/2020`} a {`31/12/2025`}. A conta soma os {194} conjuntos elétricos que atendem o Paraná" | `D/clima_do_estado.json` `periodo`, `quantidade_de_conjuntos` | 2020–2025 | SC (mesmo teste de A135) | verificada (são só os conjuntos das 5 distribuidoras) |
| A173 | `clima.astro`:92-102 | "{23,0} interrupções iniciadas por dia em cada conjunto, em {12.450} dias"; "{6,8} ... em {321.242} dias" | `sensibilidade[em uso]` | 2020–2025 | nenhum | sem teste |
| A174 | `clima.astro`:106-108 | "Começaram em tempo bom {88%} das interrupções não programadas do período" | `percentual_em_tempo_bom` = tempo bom ÷ (clima severo + tempo bom) | 2020–2025 | nenhum | corrigida ("em dias com medição"; teste `numeros_exibidos`) |
| A175 | `clima.astro`:111-113 | "{30.910} dias de conjunto fora das duas categorias" | `sensibilidade[em uso].dias_sem_dado` | 2020–2025 | nenhum | sem teste |
| A176 | `clima.astro`:126-132 | totais "Dias de clima severo 285.730"; "Dias de tempo bom 2.170.231" | `interrupcoes_em_clima_severo`, `interrupcoes_em_tempo_bom` | 2020–2025 | nenhum | sem teste |
| A177 | `clima.astro`:141-146 | "chuva de 30, 40 e 50 mm e rajada de 50, 60 e 70 `km/h.` Nas {9} combinações ... de {2,4} a {3,3} vezes ... de {77%} a {92%}" | `sensibilidade` via `resumirSensibilidade` | 2020–2025 | `dados_do_mapa`.`test.ts` (função); NP confere a mesma faixa no ADR | sem teste (nesta página) |
| A178 | `clima.astro`:153-158 | "até o limite de {3} estações e de {100} km. Só com a estação mais próxima, {117.776} dias de conjunto ficariam sem dado; com as estações seguintes, ficaram {30.910}." | `D/clima_do_estado.json` `dias_sem_dado_so_com_a_estacao_mais_proxima`; `sensibilidade[em uso].dias_sem_dado` | 2020–2025 | nenhum | sem teste |
| A179 | `clima.astro`:169-193 | tabela "Estações do INMET usadas ... Dias com medição no período" [44 estações; A707: 2.467 ... A807: 2.524] | `D/clima_do_estado.json` `estacoes[].dias_com_medicao` (todos os dias do arquivo do INMET, até cerca de `27/11/2026`) | a página diz 2020–2025 (2.192 dias), mas 13 estações passam de 2.192 | nenhum | corrigida (período da análise; teste `test_dias_com_medicao_das_estacoes_do_estado`...) |
| A180 | `pages/ranking.astro`:34-36 | "Os {167} conjuntos elétricos que atendem o Paraná, ordenados pela relação entre o DEC apurado em {2025} e o limite" | `D/ranking_de_conjuntos.json` | 2025 | SC (167 fixo) | verificada (são só os conjuntos das 5 distribuidoras com 2025 completo) |
| A181 | `ranking.astro`:39-40 | "Em {2025}, {35} dos {167} conjuntos tiveram DEC acima do limite." | idem | 2025 | nenhum nesta página | sem teste |
| A182 | `ranking.astro`:40-41 | "Cada conjunto tem um limite próprio, que considera as características da região atendida" | nenhum dado; regra da ANEEL (PRODIST, Módulo 8) | — | nenhum | corrigida (cita o PRODIST, Módulo 8) |
| A183 | `ranking.astro`:47-66 | "`{posicao}`º `{nome}` `{razao}`% do limite, acima do limite. DEC de `{dec}` h para limite de `{limite}` h. FEC de `{fec}` para limite de `{limite}`. `{consumidores}` consumidores. `{sigla}`. Municípios: `{lista}`." [1º Tunas 278%, 41,75 h para 15,00 h ...] | `D/ranking_de_conjuntos.json` `conjuntos[]` | 2025 | TDP `test_cada_conjunto_aparece_uma_vez_no_ranking_e_no_mapa` (só unicidade) | sem teste |
| A184 | `pages/metodologia.astro` (Fontes) | "As páginas foram geradas em {`14/12/2026`} e são refeitas uma vez por semana. O período analisado começa em {2020}." | `D/metadados.json` `gerado_em`, `primeiro_ano`; cron semanal | — | nenhum | sem teste |
| A185 | `metodologia.astro`:99 | "conforme o cadastro de cada um no portal, consultado em `13/12/2026`" | registro de consulta, não versionado | — | nenhum | sem teste |
| A186 | `metodologia.astro`:104-105 | "(Decreto nº `8.777/2016`, art. 3º, IV, e art. 4º)" | norma externa | — | nenhum | sem teste (conferir a redação na fonte oficial) |
| A187 | `metodologia.astro`:108-112 | citação do INMET, "publicada em `26/06/2024`" | página externa | — | nenhum | sem teste |
| A188 | `metodologia.astro`:121-122 | "licença Creative Commons Atribuição-SemDerivações 3.0" | página externa | — | nenhum | sem teste |
| A189 | `metodologia.astro`:129-140 | "Entram {5} distribuidoras ... (CNPJ ...). Com isso, os {399} municípios do estado têm página" | `D/metadados.json` `distribuidoras`, `quantidade_de_municipios`; `D/mapa.json` `municipios_sem_dados` (vazio) | — | NP (5); TDP `test_cada_municipio_tem_uma_pagina_com_o_mesmo_codigo_do_mapa` | verificada |
| A190 | `metodologia.astro`:146-150 | "como as registradas com as siglas CELESC, CERAL-DIS e CASTRO-DIS" | nada em `data/processed` | — | SC (mesmo teste de A041; só o texto) | corrigida (cita a ligação conjunto–município da ANEEL) |
| A191 | `metodologia.astro`:152-155 | "há municípios homônimos de Santa Catarina gravados com o código do Paraná e linhas em municípios de São Paulo e de Minas Gerais" | nada em `data/processed` | 2026 | SC (só o texto) | verificada pela auditoria no arquivo bruto de 2026 |
| A192 | `metodologia.astro`:165-168 | "até que juntos alcancem {80%} das interrupções do município" | `D/metadados.json` `parcela_minima_das_interrupcoes` | 2026 | nenhum | sem teste |
| A193 | `metodologia.astro`:177-182 | "Em janeiro de 2022 a distribuidora redividiu parte da rede: conjuntos antigos deixaram de ter dados publicados e conjuntos novos começaram." | dados: os 82 conjuntos novos das páginas têm o primeiro indicador em 2022; o ato da distribuidora não está nos dados | 2022 | nenhum | corrigida (reescrita como fato dos dados: indicadores publicados) |
| A194 | `metodologia.astro`:190-210 | tabela "fora das páginas de município" [2020: 440.544, 28.430, 6,5% ... 2026: 526.098, 11.155, 2,1%] | `D/mapa.json` `interrupcoes_fora_das_paginas_por_ano` | 2020–2026 | TP (fixture) | sem teste |
| A195 | `metodologia.astro`:249-252 | "{27} conjuntos que deixaram de existir antes dessa data não têm contorno"; "na versão de `31/12/2025`" | `D/mapa.json` `conjuntos` (194) menos `D/malha_dos_conjuntos.geojson` (167 formas) | — | SC "toda forma da camada de conjuntos tem dados para pintar" (só o inverso) | sem teste |
| A196 | `metodologia.astro`:265-266 | "Um ano com menos de 12 meses publicados aparece como incompleto e não entra no ranking." | idem A035 | — | TP (fixture) | sem teste |
| A197 | `metodologia.astro`:284-285 | "3 minutos ou mais, que é o critério da regulação para interrupção de longa duração" | PRODIST, Módulo 8 (não citado na frase) | — | nenhum | sem teste (citar a norma) |
| A198 | `metodologia.astro`:299-300 | "no arquivo de 2026 há fins registrados anos depois do início" | só na auditoria | 2026 | nenhum | verificada (maior duração no arquivo de 2026: 1.779 dias, fim em `15/07/2031`) |
| A199 | `metodologia.astro`:304-307 | "o de 2025 não tem junho da Copel, e o de 2022 não tem agosto da COCEL" | `D/distribuidoras.json` `meses_sem_interrupcoes_no_arquivo` | — | SC (mesmo teste de A041: "não tem junho da Copel") | verificada |
| A200 | `metodologia.astro`:328-330 | "na hora em que a chuva começa, a temperatura cai em média 3,5 °C em relação à linha anterior, e quase nada na linha seguinte" | nenhum dado versionado | — | nenhum | removida do site (a conferência com os dados fica no relatório de verificação) |
| A201 | `metodologia.astro`:343-352 | "(PR, SC, SP e MS) ... ao menos {18} horas ... no máximo {3} estações, a até {100} km ... hoje fica a no máximo {83} km" | `D/metadados.json` `escolha_de_estacoes`, `limiares_de_clima`; `D/clima_do_estado.json` `maior_distancia_da_estacao_mais_proxima_em_quilometros` | 2020–2025 | nenhum | sem teste |
| A202 | `metodologia.astro`:358-361 | "rajada de vento de {60} `km/h` ou mais, ou chuva acumulada de {50} mm ou mais no dia" | `D/metadados.json` | — | nenhum | sem teste |
| A203 | `metodologia.astro`:376-381 | "{117.776} dias de conjunto ficariam sem dado ... ficaram {30.910}, de um total de {364.602}" | `D/clima_do_estado.json`; 12.450 + 321.242 + 30.910 = 364.602 | 2020–2025 | nenhum | sem teste |
| A204 | `metodologia.astro`:395-401 | "chuva de 30, 40 e 50 mm e rajada de 50, 60 e 70 `km/h`, somando os {194} conjuntos elétricos do estado de {`01/01/2020`} a {`31/12/2025`}" | `sensibilidade`; `quantidade_de_conjuntos`; `periodo` | 2020–2025 | nenhum | sem teste |
| A205 | `metodologia.astro`:403 | tabela de sensibilidade do estado `[30/50`: 33.010 dias, 16,6, 6,4, 2,6 vezes, 77% ... `50/70`: 6.905, 26,0, 7,0, 3,7 vezes, 92%] | `D/clima_do_estado.json` `sensibilidade` | 2020–2025 | NP (só a faixa, no ADR) | sem teste |
| A206 | `metodologia.astro`:405-415 | "As duas constatações se mantêm nas {9} combinações. Um dia de clima severo teve de {2,4} a {3,3} vezes ... de {77%} a {92%}" | `resumirSensibilidade` | 2020–2025 | `dados_do_mapa`.`test.ts` (função) | sem teste |
| A207 | `metodologia.astro`:426-427 | "Limiares mais baixos classificam mais dias como de clima severo ... e a diferença entre os grupos diminui." | `sensibilidade`: dias severos e razão crescem e caem com o limiar (razão de 2,61 em `30/50` a 3,71 em `50/70`) | 2020–2025 | nenhum | sem teste |
| A208 | `metodologia.astro`:426-429 | "inclusive dias de chuva comum"; "em municípios pequenos, com poucos dias de clima severo, os números variam mais" | nenhum dado define "chuva comum" nem mede a variação por tamanho | — | nenhum | removida (reescrita só com o que a tabela mostra) |
| A209 | `dados/compensacoes.ts` (metodologia, página inicial e municípios) | "no arquivo da ANEEL de 2020 a 2026, as compensações a unidades consumidoras por trimestre e por ano só têm valores até 2021, e as de situação de emergência só aparecem em 2026" | `data/processed` só tem o total anual | 2020–2026 | nenhum | corrigida e verificada (consulta no arquivo de compensações, relatório de verificação) |

## Site: sobre, seus direitos e rodapé

| ID | Onde | Texto | Dado | Período | Teste | Status |
|---|---|---|---|---|---|---|
| A210 | `pages/sobre.astro` (primeiro parágrafo) | "mostra o resultado para os {399} municípios do estado" | `D/metadados.json` | — | TDP (399 nos dados) | verificada |
| A211 | `sobre.astro`:25 | "A ANEEL publica todas as interrupções de energia registradas pelas distribuidoras" | contradiz `D/distribuidoras.json` `meses_sem_interrupcoes_no_arquivo` | — | nenhum | corrigida ("as interrupções que as distribuidoras informam") |
| A212 | `sobre.astro`:26 | "São arquivos grandes, com milhões de linhas" | só na auditoria | — | nenhum | verificada (idem A005) |
| A213 | `sobre.astro`:64-65 | "conferida a cada construção do site com simulações de protanopia, deuteranopia, tritanopia e tons de cinza" | `site/tests/acessibilidade_das_cores.test.ts` roda em `npm test` e na integração contínua, não em `npm run build` | — | `acessibilidade_das_cores`.`test.ts` | corrigida ("conferida por teste a cada envio") |
| A214 | `pages/seus-direitos.astro`:47 | "{Copel Distribuição}, que atende a maior parte do Paraná" | `D/mapa.json` `municipios[].distribuidoras`: COPEL-DIS em 395 dos 399 municípios | — | nenhum | sem teste |
| A215 | `seus-direitos.astro`:78 | "O atendimento é gratuito, pelo telefone 167" | página da ANEEL (link na própria página) | — | nenhum | sem teste (fonte externa) |
| A216 | `layouts/Pagina.astro`:113 | "Páginas geradas em {`14/12/2026`}. Dados: ANEEL, INMET e IBGE." | `D/metadados.json` `gerado_em` | — | nenhum | sem teste |
| A217 | `components/FonteDosDados.astro` | "Fonte: `{nome}` (dados de {`dd/mm/aaaa`}). Cálculo próprio; veja a metodologia." | `D/metadados.json` `fontes.*.atualizado_em` | — | `site/tests/verificar_site.test.ts` (presença da fonte em cada figura) | verificada |
| A218 | `configuracao_do_site.ts`:13-16 | "Os números são calculados a partir de dados abertos e podem conter erros; em caso de dúvida, vale a fonte original." | — | — | `site/tests/verificar_site.test.ts` (presença dos avisos) | verificada |
| A219 | `clima.astro`, "Quantas vezes mais?"; `metodologia.astro` | "um dia de clima severo teve {3,1} vezes as interrupções não programadas de um dia de tempo bom"; tabela com seis valores [3,4; 3,1; 2,8; 3,0; 2,7; 2,5] | `D/clima_do_estado.json` `sensibilidade[em uso].razao_ajustada`; `razao_por_metodo` | 2020–2025 | `site/tests/numeros_exibidos.test.ts`; recálculo independente | verificada |
| A220 | `metodologia.astro` | "A unidade contada é o registro do arquivo, e não o evento" | regra de `caiualuz/limpeza/interrupcoes.py` (só linhas idênticas são descartadas) | — | `tests/test_limpeza_interrupcoes.py` | verificada |
| A221 | `metodologia.astro`, "Quanto do ano a estação precisa ter medido" | cobertura mínima de {50%}; tabela com quatro cortes [pares de município e ano: 2.394, 2.149, 2.027, 1.978; razão: 3,1 em todos]; "A conclusão do estado é a mesma em todas" | `D/clima_do_estado.json` `sensibilidade_da_cobertura`; `D/metadados.json` `limiares_de_clima` | 2020–2025 | SC "a metodologia traz a tabela das coberturas"; TDP `test_a_conclusao_do_estado_se_mantem_com_todos_os_cortes_de_cobertura`; recálculo independente | verificada |
| A222 | `dados/cobertura.ts` (mapa e páginas) | "sem dado (a estação do INMET mediu menos de {50%} dos dias do ano)" | `clima.cobertura_por_ano` | 2020–2026 | SC "nenhum município abaixo da cobertura mínima mostra número"; TDP `test_nenhum_par_de_municipio_e_ano_abaixo_da_cobertura_minima_aparece_com_numero` | verificada |
| A223 | `metodologia.astro` | "458.581 registros de 3 minutos ou mais, e o de 2025, 334.683: 37% a mais [...] 415.540: 24% a mais" (área de concessão da Copel Distribuição) | `docs/auditoria-dados.md`, última seção | janeiro a setembro, sem junho | nenhum | sem teste (consulta nos arquivos de `12/11/2026`) |
