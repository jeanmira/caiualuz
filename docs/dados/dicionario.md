# Dicionário de dados

Gerado por `python -m scripts.dicionario_de_dados`: não edite à mão. Nomes, tipos,
faixas e nulos das tabelas validadas vêm dos esquemas Pandera de
[`src/caiualuz/esquemas.py`](../../src/caiualuz/esquemas.py). Os textos ficam em
[`descricoes.toml`](descricoes.toml). Um teste falha se esta página ficar diferente dos
esquemas ou dos arquivos publicados.

Veja também o [modelo](modelo.md) e o [fluxo](fluxo.md).

## Bruto

### Interrupções brutas, formato até 2025

As colunas que o pipeline lê de cada arquivo anual, de 2020 a 2025.

- **Granularidade:** uma interrupção em um conjunto elétrico
- **Chave única:** nenhuma: a fonte repete linhas, e até o identificador se repete
- **Origem:** `interrupcoes-energia-eletrica-<ano>.parquet`. [ANEEL, Interrupções de energia elétrica nas redes de distribuição](https://dadosabertos.aneel.gov.br/dataset/interrupcoes-de-energia-eletrica-nas-redes-de-distribuicao)
- **Validação:** esquema Pandera

| Coluna | Descrição | Tipo | Unidade | Faixa válida | Aceita nulo |
|---|---|---|---|---|---|
| `NumCPFCNPJ` | CNPJ da distribuidora | número | — | — | sim |
| `IdeConjuntoUnidadeConsumidora` | Código do conjunto elétrico | número | — | — | não |
| `NumOrdemInterrupcao` | Identificador da interrupção na distribuidora | texto | — | — | sim |
| `DscConjuntoUnidadeConsumidora` | Nome do conjunto | texto | — | — | sim |
| `DatInicioInterrupcao` | Início, em horário local | data e hora | — | — | sim |
| `DatFimInterrupcao` | Fim, em horário local | data e hora | — | — | sim |
| `DscTipoInterrupcao` | Programada ou não programada | texto | — | — | sim |
| `DscFatoGeradorInterrupcao` | Origem, tipo, causa e detalhe num texto só | texto | — | — | sim |
| `IdeMotivoInterrupcao` | Código do motivo de expurgo | número | — | — | sim |
| `NumUnidadeConsumidora` | Unidades consumidoras atingidas | número | unidades | — | sim |

### Interrupções brutas, formato a partir de 2026

O formato novo, que traz o município de cada registro. A ANEEL já o publicou com as colunas em texto e em número: o pipeline lê os dois.

- **Granularidade:** uma interrupção em um conjunto e um município
- **Chave única:** nenhuma
- **Origem:** `interrupcoes-energia-eletrica-<ano>.parquet`. [ANEEL, Interrupções de energia elétrica nas redes de distribuição](https://dadosabertos.aneel.gov.br/dataset/interrupcoes-de-energia-eletrica-nas-redes-de-distribuicao)
- **Validação:** esquema Pandera

| Coluna | Descrição | Tipo | Unidade | Faixa válida | Aceita nulo |
|---|---|---|---|---|---|
| `NumCNPJDistribuidora` | CNPJ da distribuidora | texto ou número | — | — | sim |
| `CodConjUnidadeConsumidora` | Código do conjunto elétrico | texto ou número | — | — | não |
| `CodInterrupcao` | Identificador da interrupção | texto | — | — | sim |
| `DscConjuntoUnidadeConsumidora` | Nome do conjunto | texto | — | — | sim |
| `CodMunicipioIBGE` | Código do município no IBGE | texto ou número | — | — | sim |
| `DatInicioInterrupcao` | Início, em horário local | data e hora | — | — | sim |
| `DatFimInterrupcao` | Fim, em horário local | data e hora | — | — | sim |
| `DscFatoGeradorTipo` | Programada ou não programada | texto | — | — | sim |
| `DscFatoGeradorCausa` | Causa informada pela distribuidora | texto | — | — | sim |
| `DscMotivoExpurgo` | Motivo de expurgo, por extenso | texto | — | — | sim |
| `QtdConsumidoresAfetados` | Unidades consumidoras atingidas | texto ou número | unidades | — | sim |

### Indicadores mensais brutos

DEC, FEC e quantidade de consumidores, como a ANEEL publica.

- **Granularidade:** um indicador de um conjunto em um mês
- **Chave única:** conferida depois da limpeza
- **Origem:** `indicadores-continuidade-coletivos-<década>.parquet`. [ANEEL, Indicadores coletivos de continuidade](https://dadosabertos.aneel.gov.br/dataset/indicadores-coletivos-de-continuidade-dec-e-fec)
- **Validação:** esquema Pandera

| Coluna | Descrição | Tipo | Unidade | Faixa válida | Aceita nulo |
|---|---|---|---|---|---|
| `NumCNPJ` | CNPJ da distribuidora | número | — | — | sim |
| `IdeConjUndConsumidoras` | Código do conjunto elétrico | número | — | — | não |
| `DscConjUndConsumidoras` | Nome do conjunto | texto | — | — | sim |
| `SigIndicador` | Sigla do indicador | texto | — | — | sim |
| `AnoIndice` | Ano do indicador | número | — | — | sim |
| `NumPeriodoIndice` | Mês do indicador | número | — | — | sim |
| `VlrIndiceEnviado` | Valor do indicador no mês | número | — | — | sim |
| `DatGeracaoConjuntoDados` | Data em que a ANEEL gerou o arquivo | data | — | — | sim |

### Limites brutos

Limites anuais de DEC e FEC fixados pela ANEEL.

- **Granularidade:** um limite de um conjunto em um ano
- **Chave única:** conferida depois da limpeza
- **Origem:** `indicadores-continuidade-coletivos-limite.csv`. [ANEEL, Indicadores coletivos de continuidade](https://dadosabertos.aneel.gov.br/dataset/indicadores-coletivos-de-continuidade-dec-e-fec)
- **Validação:** esquema Pandera

| Coluna | Descrição | Tipo | Unidade | Faixa válida | Aceita nulo |
|---|---|---|---|---|---|
| `NumCNPJ` | CNPJ da distribuidora | número | — | — | sim |
| `IdeConjUndConsumidoras` | Código do conjunto elétrico | número | — | — | não |
| `SigIndicador` | Sigla do indicador | texto | — | — | sim |
| `AnoLimiteQualidade` | Ano do limite | texto | — | — | sim |
| `VlrLimite` | Valor do limite, com vírgula decimal | texto | — | — | sim |

## Referência

### Distribuidoras

As distribuidoras analisadas, escolhidas na configuração.

- **Granularidade:** uma distribuidora
- **Chave única:** `cnpj`
- **Origem:** Configuração do projeto, em [config/projeto.toml](../../config/projeto.toml)
- **Validação:** sem esquema próprio

| Coluna | Descrição | Tipo | Unidade | Faixa válida | Aceita nulo |
|---|---|---|---|---|---|
| `sigla` | Sigla da distribuidora nos arquivos da ANEEL | texto | — | — | não |
| `nome` | Nome | texto | — | — | não |
| `cnpj` | CNPJ da distribuidora | texto | — | — | não |
| `atua_somente_no_estado` | Se a distribuidora só tem concessão no estado; as demais ficam fora dos autos de infração | sim ou não | — | — | não |

### Conjuntos elétricos

Entidade montada a partir dos indicadores mensais, e não um arquivo da ANEEL. A vigência vem dos meses com DEC publicado: o começo do primeiro e o fim do último. Um conjunto que para antes do último mês da sua distribuidora é tratado como extinto.

- **Granularidade:** um conjunto elétrico do estado
- **Chave única:** `codigo_do_conjunto`
- **Origem:** em memória: `TabelasDasDistribuidoras`, em `src/caiualuz/leitura.py`. [ANEEL, Indicadores coletivos de continuidade](https://dadosabertos.aneel.gov.br/dataset/indicadores-coletivos-de-continuidade-dec-e-fec)
- **Validação:** sem esquema próprio

| Coluna | Descrição | Tipo | Unidade | Faixa válida | Aceita nulo |
|---|---|---|---|---|---|
| `codigo_do_conjunto` | Código do conjunto elétrico na ANEEL | inteiro | — | maior que 0 | não |
| `cnpj_da_distribuidora` | CNPJ da distribuidora, como número | inteiro | — | maior que 0 | não |
| `nome_do_conjunto` | Nome do conjunto elétrico | texto | — | — | não |
| `inicio_do_conjunto` | Primeiro dia do primeiro mês com DEC publicado | data | — | — | não |
| `fim_do_conjunto` | Último dia do último mês com DEC publicado | data | — | — | não |

### Municípios

Os municípios do estado com interrupções registradas, com os conjuntos e as estações que valem para cada um.

- **Granularidade:** um município
- **Chave única:** `codigo_ibge`
- **Origem:** IBGE, [Censo 2022, tabela 4709](https://sidra.ibge.gov.br/tabela/4709), e malha municipal ([cópia no repositório](../../data/referencia/ibge/FONTE.md)) e [ANEEL, Interrupções de energia elétrica nas redes de distribuição](https://dadosabertos.aneel.gov.br/dataset/interrupcoes-de-energia-eletrica-nas-redes-de-distribuicao)
- **Validação:** sem esquema próprio

| Coluna | Descrição | Tipo | Unidade | Faixa válida | Aceita nulo |
|---|---|---|---|---|---|
| `nome` | Nome | texto | — | — | não |
| `sigla_da_unidade_federativa` | Sigla do estado | texto | — | — | não |
| `endereco_da_pagina` | Nome usado no endereço da página | texto | — | — | não |
| `codigo_ibge` | Código do município no IBGE | texto | — | 7 dígitos | não |
| `conjuntos_principais` | Conjuntos que somam 80% das interrupções do município, com a parcela de cada um | lista | — | — | não |
| `estacoes` | Estações consultadas, da mais próxima para a mais distante | lista | — | — | não |
| `conjuntos_antecessores` | Conjuntos extintos que atendiam o município antes de o mais antigo dos atuais começar | lista | — | — | não |

### Estações meteorológicas

Identificação lida das primeiras linhas do arquivo de cada estação.

- **Granularidade:** uma estação automática
- **Chave única:** `codigo_inmet`
- **Origem:** [INMET, Dados históricos das estações automáticas](https://portal.inmet.gov.br/dadoshistoricos)
- **Validação:** sem esquema próprio

| Coluna | Descrição | Tipo | Unidade | Faixa válida | Aceita nulo |
|---|---|---|---|---|---|
| `codigo_inmet` | Código da estação no INMET | texto | — | — | não |
| `nome` | Nome | texto | — | — | não |
| `latitude` | Latitude | decimal | graus | — | não |
| `longitude` | Longitude | decimal | graus | — | não |
| `sigla_da_unidade_federativa` | Sigla do estado | texto | — | — | não |

### Estações de cada município

Tabela de ligação entre município e estação: até 3 estações, a até 100 km do centro do município, da mais próxima para a mais distante.

- **Granularidade:** uma estação consultada por um município
- **Chave única:** município e estação
- **Origem:** [INMET, Dados históricos das estações automáticas](https://portal.inmet.gov.br/dadoshistoricos) e IBGE, [Censo 2022, tabela 4709](https://sidra.ibge.gov.br/tabela/4709), e malha municipal ([cópia no repositório](../../data/referencia/ibge/FONTE.md))
- **Validação:** sem esquema próprio

| Coluna | Descrição | Tipo | Unidade | Faixa válida | Aceita nulo |
|---|---|---|---|---|---|
| `codigo_inmet` | Código da estação no INMET | texto | — | — | não |
| `nome` | Nome | texto | — | — | não |
| `distancia_em_quilometros` | Distância do centro do município à estação | decimal | km | até 100 | não |
| `sigla_da_unidade_federativa` | Sigla do estado | texto | — | — | não |

## Limpo

### Interrupções padronizadas de um arquivo anual

Os dois formatos convertidos para as mesmas colunas, sem as linhas repetidas por inteiro.

- **Granularidade:** uma interrupção em um conjunto (a partir de 2026, também em um município)
- **Chave única:** nenhuma: ver [esquemas](../verificacao/esquemas.md)
- **Origem:** [ANEEL, Interrupções de energia elétrica nas redes de distribuição](https://dadosabertos.aneel.gov.br/dataset/interrupcoes-de-energia-eletrica-nas-redes-de-distribuicao)
- **Validação:** esquema Pandera
- **Regras entre colunas:** o fim não pode ser antes do início; só entra na contagem a interrupção de 3 minutos ou mais; duração igual a fim menos início

| Coluna | Descrição | Tipo | Unidade | Faixa válida | Aceita nulo |
|---|---|---|---|---|---|
| `identificador_da_interrupcao` | Identificador da interrupção; sai depois de descartar linhas repetidas | texto | — | — | sim |
| `cnpj_da_distribuidora` | CNPJ da distribuidora, como número | inteiro | — | maior que 0 | não |
| `codigo_do_conjunto` | Código do conjunto elétrico na ANEEL | inteiro | — | 0 ou mais | não |
| `nome_do_conjunto` | Nome do conjunto elétrico | texto | — | — | sim |
| `codigo_ibge_do_municipio` | Código do município no IBGE; ausente nas interrupções até 2025 | texto | — | código IBGE com sete dígitos e estado existente | sim |
| `inicio` | Início, em horário local | data e hora | — | — | sim |
| `fim` | Fim, em horário local | data e hora | — | — | sim |
| `duracao_em_minutos` | Fim menos início | decimal | minutos | um número finito maior ou igual a 0 | sim |
| `programada` | Se a interrupção foi programada | sim ou não | — | — | não |
| `causa` | Categoria de causa informada pela distribuidora | texto | — | — | sim |
| `motivo_do_expurgo` | Motivo pelo qual a interrupção sai do DEC e do FEC | texto | — | — | sim |
| `unidades_consumidoras_atingidas` | Unidades consumidoras atingidas; ausente na fonte vira 0 | inteiro | unidades | 0 ou mais | não |
| `entra_na_contagem` | Se durou 3 minutos ou mais | sim ou não | — | — | não |

### Interrupções do período

Todos os anos juntos, só com os conjuntos que atendem o estado. É a tabela de onde saem as contagens.

- **Granularidade:** uma interrupção em um conjunto (a partir de 2026, também em um município)
- **Chave única:** nenhuma: ver [esquemas](../verificacao/esquemas.md)
- **Origem:** [ANEEL, Interrupções de energia elétrica nas redes de distribuição](https://dadosabertos.aneel.gov.br/dataset/interrupcoes-de-energia-eletrica-nas-redes-de-distribuicao)
- **Validação:** esquema Pandera
- **Regras entre colunas:** o fim não pode ser antes do início; só entra na contagem a interrupção de 3 minutos ou mais; duração igual a fim menos início

| Coluna | Descrição | Tipo | Unidade | Faixa válida | Aceita nulo |
|---|---|---|---|---|---|
| `cnpj_da_distribuidora` | CNPJ da distribuidora, como número | inteiro | — | maior que 0 | não |
| `codigo_do_conjunto` | Código do conjunto elétrico na ANEEL | inteiro | — | maior que 0 | não |
| `nome_do_conjunto` | Nome do conjunto elétrico | texto | — | — | sim |
| `codigo_ibge_do_municipio` | Código do município no IBGE; ausente nas interrupções até 2025 | texto | — | código IBGE com sete dígitos e estado existente | sim |
| `inicio` | Início, em horário local | data e hora | — | dentro do período analisado | não |
| `fim` | Fim, em horário local | data e hora | — | — | sim |
| `duracao_em_minutos` | Fim menos início | decimal | minutos | um número finito maior ou igual a 0 | sim |
| `programada` | Se a interrupção foi programada | sim ou não | — | — | não |
| `causa` | Categoria de causa informada pela distribuidora | texto | — | — | sim |
| `motivo_do_expurgo` | Motivo pelo qual a interrupção sai do DEC e do FEC | texto | — | — | sim |
| `unidades_consumidoras_atingidas` | Unidades consumidoras atingidas; ausente na fonte vira 0 | inteiro | unidades | 0 ou mais | não |
| `entra_na_contagem` | Se durou 3 minutos ou mais | sim ou não | — | — | não |

### Indicadores mensais

DEC, FEC e consumidores de cada mês, com tipos e nomes do projeto.

- **Granularidade:** um indicador de um conjunto em um mês
- **Chave única:** `codigo_do_conjunto`, `indicador`, `ano`, `mes`
- **Origem:** [ANEEL, Indicadores coletivos de continuidade](https://dadosabertos.aneel.gov.br/dataset/indicadores-coletivos-de-continuidade-dec-e-fec)
- **Validação:** esquema Pandera

| Coluna | Descrição | Tipo | Unidade | Faixa válida | Aceita nulo |
|---|---|---|---|---|---|
| `cnpj_da_distribuidora` | CNPJ da distribuidora, como número | inteiro | — | maior que 0 | não |
| `codigo_do_conjunto` | Código do conjunto elétrico na ANEEL | inteiro | — | maior que 0 | não |
| `nome_do_conjunto` | Nome do conjunto elétrico | texto | — | — | sim |
| `indicador` | Sigla: `DEC`, `FEC` ou a de consumidores | texto | — | — | não |
| `ano` | Ano | inteiro | — | 1978 ou mais | não |
| `mes` | Mês | inteiro | — | de 1 a 12 | não |
| `valor` | Valor do indicador no mês | decimal | horas (DEC), interrupções (FEC) ou consumidores | um número finito maior ou igual a 0 | sim |
| `data_de_geracao` | Data em que a ANEEL gerou o arquivo | data | — | — | sim |

### Limites de DEC e FEC

O limite que a ANEEL fixa para cada conjunto em cada ano.

- **Granularidade:** um limite de um conjunto em um ano
- **Chave única:** `codigo_do_conjunto`, `indicador`, `ano`
- **Origem:** [ANEEL, Indicadores coletivos de continuidade](https://dadosabertos.aneel.gov.br/dataset/indicadores-coletivos-de-continuidade-dec-e-fec)
- **Validação:** esquema Pandera

| Coluna | Descrição | Tipo | Unidade | Faixa válida | Aceita nulo |
|---|---|---|---|---|---|
| `codigo_do_conjunto` | Código do conjunto elétrico na ANEEL | inteiro | — | maior que 0 | não |
| `indicador` | Sigla: `DEC`, `FEC` ou a de consumidores | texto | — | — | não |
| `ano` | Ano | inteiro | — | 1978 ou mais | não |
| `limite` | Limite anual do indicador | decimal | horas (DEC) ou interrupções (FEC) | um número finito maior ou igual a 0 | sim |

### Ligação entre conjuntos e municípios

Tabela de ligação da relação N:N. O arquivo não traz datas e ainda lista conjuntos extintos: a vigência vem da entidade Conjuntos. É assim que os conjuntos que existiram até 2021 continuam ligados aos municípios deles.

- **Granularidade:** um par de conjunto e município
- **Chave única:** `codigo_do_conjunto`, `codigo_ibge_do_municipio`
- **Origem:** `indqual-municipio.csv`. [ANEEL, Indicadores de qualidade por município](https://dadosabertos.aneel.gov.br/dataset/indqual-municipio)
- **Validação:** esquema Pandera

| Coluna | Descrição | Tipo | Unidade | Faixa válida | Aceita nulo |
|---|---|---|---|---|---|
| `codigo_do_conjunto` | Código do conjunto elétrico na ANEEL | inteiro | — | maior que 0 | não |
| `codigo_ibge_do_municipio` | Código do município no IBGE; ausente nas interrupções até 2025 | texto | — | código IBGE com sete dígitos e estado existente | não |
| `nome_do_municipio` | Nome do município no arquivo da ANEEL | texto | — | — | sim |
| `sigla_da_unidade_federativa` | Sigla do estado | texto | — | — | não |

### Medições horárias

Chuva e rajada de uma estação, hora a hora. A estação é a do arquivo, e não uma coluna.

- **Granularidade:** uma hora de uma estação
- **Chave única:** estação e `instante_em_utc` (horas repetidas entre arquivos saem no resumo diário)
- **Origem:** `<ano>.zip`, com um CSV por estação. [INMET, Dados históricos das estações automáticas](https://portal.inmet.gov.br/dadoshistoricos)
- **Validação:** esquema Pandera

| Coluna | Descrição | Tipo | Unidade | Faixa válida | Aceita nulo |
|---|---|---|---|---|---|
| `instante_em_utc` | Fim da hora medida, em UTC | data e hora | — | — | não |
| `chuva_em_milimetros` | Chuva no intervalo | decimal | mm | um número finito maior ou igual a 0 | sim |
| `rajada_em_metros_por_segundo` | Maior rajada da hora | decimal | m/s | um número finito maior ou igual a 0 | sim |

### Clima diário de uma estação

Resumo das horas de cada dia local. A estação é a chave do dicionário em memória, e não uma coluna.

- **Granularidade:** um dia de uma estação
- **Chave única:** estação e `data`
- **Origem:** [INMET, Dados históricos das estações automáticas](https://portal.inmet.gov.br/dadoshistoricos)
- **Validação:** esquema Pandera

| Coluna | Descrição | Tipo | Unidade | Faixa válida | Aceita nulo |
|---|---|---|---|---|---|
| `data` | Dia, em horário local | data | — | — | não |
| `chuva_em_milimetros` | Chuva no intervalo | decimal | mm | um número finito maior ou igual a 0 | sim |
| `rajada_maxima_em_quilometros_por_hora` | Maior rajada do dia | decimal | km/h | um número finito maior ou igual a 0 | sim |
| `horas_medidas` | Horas com chuva e rajada medidas | inteiro | horas | de 0 a 24 | não |

## Agregado

### Parcela das interrupções de cada conjunto no município

Quanto cada conjunto pesa em cada município, pelas interrupções de 2026 em diante, que informam o município. Define os conjuntos principais: do maior para o menor, até somarem 80%.

- **Granularidade:** um par de município e conjunto com interrupções
- **Chave única:** `codigo_ibge_do_municipio`, `codigo_do_conjunto`
- **Origem:** [ANEEL, Interrupções de energia elétrica nas redes de distribuição](https://dadosabertos.aneel.gov.br/dataset/interrupcoes-de-energia-eletrica-nas-redes-de-distribuicao)
- **Validação:** esquema Pandera
- **Regras entre colunas:** as parcelas de cada município somam 1

| Coluna | Descrição | Tipo | Unidade | Faixa válida | Aceita nulo |
|---|---|---|---|---|---|
| `codigo_ibge_do_municipio` | Código do município no IBGE; ausente nas interrupções até 2025 | texto | — | código IBGE com sete dígitos e estado existente | não |
| `codigo_do_conjunto` | Código do conjunto elétrico na ANEEL | inteiro | — | maior que 0 | não |
| `interrupcoes` | Quantidade de interrupções | inteiro | interrupções | maior que 0 | não |
| `parcela` | Parte das interrupções do município registrada no conjunto | decimal | fração | de 0 a 1 | não |

### Dias classificados

O tipo de cada dia para uma combinação de estações. Municípios que consultam as mesmas estações na mesma ordem compartilham a tabela.

- **Granularidade:** um dia de uma combinação de estações
- **Chave única:** combinação de estações e `data`
- **Origem:** [INMET, Dados históricos das estações automáticas](https://portal.inmet.gov.br/dadoshistoricos)
- **Validação:** esquema Pandera

| Coluna | Descrição | Tipo | Unidade | Faixa válida | Aceita nulo |
|---|---|---|---|---|---|
| `data` | Dia, em horário local | data | — | — | não |
| `tipo_de_dia` | `clima_severo`, `tempo_bom` ou `sem_dado_meteorologico` | texto | — | um dos três tipos de dia | não |
| `chuva_em_milimetros` | Chuva no intervalo | decimal | mm | um número finito maior ou igual a 0 | sim |
| `rajada_maxima_em_quilometros_por_hora` | Maior rajada do dia | decimal | km/h | um número finito maior ou igual a 0 | sim |
| `codigo_da_estacao` | Estação cuja medição valeu no dia | texto | — | — | sim |

### Indicadores anuais

Soma dos meses do DEC e do FEC, com o limite do mesmo ano.

- **Granularidade:** um conjunto em um ano
- **Chave única:** `codigo_do_conjunto`, `ano`
- **Origem:** [ANEEL, Indicadores coletivos de continuidade](https://dadosabertos.aneel.gov.br/dataset/indicadores-coletivos-de-continuidade-dec-e-fec)
- **Validação:** esquema Pandera
- **Regras entre colunas:** ano completo é o que tem 12 meses; razão igual ao apurado dividido pelo limite

| Coluna | Descrição | Tipo | Unidade | Faixa válida | Aceita nulo |
|---|---|---|---|---|---|
| `codigo_do_conjunto` | Código do conjunto elétrico na ANEEL | inteiro | — | maior que 0 | não |
| `ano` | Ano | inteiro | — | 1978 ou mais | não |
| `dec` | Duração média das interrupções por consumidor no ano | decimal | horas | um número finito maior ou igual a 0 | sim |
| `fec` | Quantidade média de interrupções por consumidor no ano | decimal | interrupções | um número finito maior ou igual a 0 | sim |
| `meses_com_dado` | Meses com valor publicado no ano | inteiro | meses | de 1 a 12 | não |
| `consumidores` | Consumidores do conjunto | inteiro | consumidores | 0 ou mais | sim |
| `limite_de_dec` | Limite de DEC do ano | decimal | horas | um número finito maior ou igual a 0 | sim |
| `razao_de_dec` | DEC dividido pelo limite; acima de 1 passou do limite | decimal | razão | um número finito maior ou igual a 0 | sim |
| `limite_de_fec` | Limite de FEC do ano | decimal | interrupções | um número finito maior ou igual a 0 | sim |
| `razao_de_fec` | FEC dividido pelo limite; acima de 1 passou do limite | decimal | razão | um número finito maior ou igual a 0 | sim |
| `ano_completo` | Se os 12 meses foram publicados | sim ou não | — | — | não |
| `nome_do_conjunto` | Nome do conjunto elétrico | texto | — | — | sim |

### Ranking dos conjuntos

Conjuntos em ordem de DEC dividido pelo limite, no último ano completo. O esquema confere estas colunas; o JSON traz outras, listadas adiante.

- **Granularidade:** um conjunto no ano de referência
- **Chave única:** `codigo_do_conjunto`
- **Origem:** [ANEEL, Indicadores coletivos de continuidade](https://dadosabertos.aneel.gov.br/dataset/indicadores-coletivos-de-continuidade-dec-e-fec)
- **Validação:** esquema Pandera

| Coluna | Descrição | Tipo | Unidade | Faixa válida | Aceita nulo |
|---|---|---|---|---|---|
| `posicao` | Posição no ranking | inteiro | — | posições 1, 2, 3... sem falhas | sim |
| `codigo_do_conjunto` | Código do conjunto elétrico na ANEEL | inteiro | — | maior que 0 | não |
| `dec` | Duração média das interrupções por consumidor no ano | decimal | horas | um número finito maior ou igual a 0 | não |
| `limite_de_dec` | Limite de DEC do ano | decimal | horas | maior que 0 | sim |
| `razao_de_dec` | DEC dividido pelo limite; acima de 1 passou do limite | decimal | razão | um número finito maior ou igual a 0 | sim |

## JSON do site

Arquivos de `data/processed`, calculados a partir das tabelas acima. Cada lista de
objetos dentro de um arquivo aparece como uma tabela. As malhas (`.geojson` e
`.topojson`) seguem o formato delas e não entram aqui.

### `ranking_de_conjuntos.json`

- **Granularidade:** o arquivo inteiro

| Coluna | Descrição | Tipo | Unidade | Faixa válida | Aceita nulo |
|---|---|---|---|---|---|
| `ano_de_referencia` | Último ano completo, usado no ranking | inteiro | — | — | não |

### `ranking_de_conjuntos.json`, em `conjuntos`

- **Granularidade:** um conjunto, do maior para o menor DEC em relação ao limite
- **Chave única:** `codigo_do_conjunto`

| Coluna | Descrição | Tipo | Unidade | Faixa válida | Aceita nulo |
|---|---|---|---|---|---|
| `codigo_do_conjunto` | Código do conjunto elétrico na ANEEL | inteiro | — | maior que 0 | não |
| `consumidores` | Consumidores do conjunto | inteiro | consumidores | 0 ou mais | sim |
| `dec` | Duração média das interrupções por consumidor no ano | decimal | horas | 0 ou mais | sim |
| `fec` | Quantidade média de interrupções por consumidor no ano | decimal | interrupções | 0 ou mais | sim |
| `limite_de_dec` | Limite de DEC do ano | decimal | horas | 0 ou mais | sim |
| `limite_de_fec` | Limite de FEC do ano | decimal | interrupções | 0 ou mais | sim |
| `municipios_atendidos` | Nomes dos municípios que o conjunto atende | lista de textos | — | — | não |
| `nome_do_conjunto` | Nome do conjunto elétrico | texto | — | — | não |
| `posicao` | Posição no ranking | inteiro | — | 1, 2, 3... sem falhas | sim |
| `razao_de_dec` | DEC dividido pelo limite; acima de 1 passou do limite | decimal | razão | 0 ou mais | sim |
| `razao_de_fec` | FEC dividido pelo limite; acima de 1 passou do limite | decimal | razão | 0 ou mais | sim |
| `sigla_da_distribuidora` | Sigla da distribuidora nos arquivos da ANEEL | texto | — | — | não |

### `mapa.json`

- **Granularidade:** o arquivo inteiro

| Coluna | Descrição | Tipo | Unidade | Faixa válida | Aceita nulo |
|---|---|---|---|---|---|
| `anos` | Anos analisados | lista de inteiros | — | — | não |
| `anos_incompletos` | Anos que não terminaram nos dados | lista de inteiros | — | — | não |
| `municipios_sem_dados` | Municípios da malha sem página | lista | — | — | não |
| `ultimo_dia_com_interrupcoes` | Dia da última interrupção publicada | data | — | — | não |

### `mapa.json`, em `municipios`

- **Granularidade:** um município
- **Chave única:** `codigo_ibge`

| Coluna | Descrição | Tipo | Unidade | Faixa válida | Aceita nulo |
|---|---|---|---|---|---|
| `codigo_ibge` | Código do município no IBGE | texto | — | 7 dígitos | não |
| `conjuntos` | Nomes dos conjuntos principais | lista de textos | — | — | não |
| `distribuidoras` | Siglas das distribuidoras que atendem o município | lista de textos | — | — | não |
| `endereco_da_pagina` | Nome usado no endereço da página | texto | — | — | não |
| `nome` | Nome | texto | — | — | não |
| `populacao` | População no Censo 2022 | inteiro | pessoas | — | não |

### `mapa.json`, em `municipios` / `indicadores_por_ano`

- **Granularidade:** um município em um ano
- **Chave única:** município e `ano`

| Coluna | Descrição | Tipo | Unidade | Faixa válida | Aceita nulo |
|---|---|---|---|---|---|
| `ano` | Ano | inteiro | — | — | não |
| `interrupcoes_por_mil_unidades_consumidoras` | Interrupções do ano por mil unidades consumidoras dos conjuntos | decimal | interrupções por mil unidades | 0 ou mais | sim |
| `mediana_de_restabelecimento_em_minutos` | Mediana da duração das não programadas | decimal | minutos | 3 ou mais | sim |
| `percentual_em_tempo_bom` | Parte das não programadas que começaram em dia de tempo bom, entre os dias com medição | decimal | % | de 0 a 100 | sim |

### `mapa.json`, em `conjuntos`

- **Granularidade:** um conjunto
- **Chave única:** `codigo_do_conjunto`

| Coluna | Descrição | Tipo | Unidade | Faixa válida | Aceita nulo |
|---|---|---|---|---|---|
| `codigo_do_conjunto` | Código do conjunto elétrico na ANEEL | inteiro | — | maior que 0 | não |
| `municipios_atendidos` | Nomes dos municípios que o conjunto atende | lista de textos | — | — | não |
| `nome_do_conjunto` | Nome do conjunto elétrico | texto | — | — | não |
| `sigla_da_distribuidora` | Sigla da distribuidora nos arquivos da ANEEL | texto | — | — | não |

### `mapa.json`, em `conjuntos` / `indicadores_por_ano`

- **Granularidade:** um conjunto em um ano
- **Chave única:** conjunto e `ano`

| Coluna | Descrição | Tipo | Unidade | Faixa válida | Aceita nulo |
|---|---|---|---|---|---|
| `ano` | Ano | inteiro | — | — | não |
| `ano_completo` | Se os 12 meses foram publicados | sim ou não | — | — | não |
| `consumidores` | Consumidores do conjunto | inteiro | consumidores | 0 ou mais | sim |
| `dec` | Duração média das interrupções por consumidor no ano | decimal | horas | 0 ou mais | sim |
| `fec` | Quantidade média de interrupções por consumidor no ano | decimal | interrupções | 0 ou mais | sim |
| `limite_de_dec` | Limite de DEC do ano | decimal | horas | 0 ou mais | sim |
| `limite_de_fec` | Limite de FEC do ano | decimal | interrupções | 0 ou mais | sim |
| `meses_com_dado` | Meses com valor publicado no ano | inteiro | meses | de 1 a 12 | não |
| `razao_de_dec` | DEC dividido pelo limite; acima de 1 passou do limite | decimal | razão | 0 ou mais | sim |
| `razao_de_fec` | FEC dividido pelo limite; acima de 1 passou do limite | decimal | razão | 0 ou mais | sim |

### `mapa.json`, em `interrupcoes_fora_das_paginas_por_ano`

- **Granularidade:** um ano
- **Chave única:** `ano`

| Coluna | Descrição | Tipo | Unidade | Faixa válida | Aceita nulo |
|---|---|---|---|---|---|
| `ano` | Ano | inteiro | — | — | não |
| `fora_das_paginas` | Interrupções de conjuntos que não estão em nenhuma página | inteiro | interrupções | 0 ou mais | não |
| `interrupcoes` | Quantidade de interrupções | inteiro | interrupções | 0 ou mais | não |
| `percentual_fora_das_paginas` | As mesmas, em relação ao total do ano | decimal | % | de 0 a 100 | não |

### `distribuidoras.json`, em `distribuidoras`

- **Granularidade:** uma distribuidora
- **Chave única:** `sigla`

| Coluna | Descrição | Tipo | Unidade | Faixa válida | Aceita nulo |
|---|---|---|---|---|---|
| `nome` | Nome | texto | — | — | não |
| `quantidade_de_conjuntos` | Quantidade de conjuntos | inteiro | conjuntos | — | não |
| `sigla` | Sigla da distribuidora nos arquivos da ANEEL | texto | — | — | não |

### `distribuidoras.json`, em `interrupcoes_por_ano`

- **Granularidade:** um ano, com cada conjunto contado uma vez
- **Chave única:** `ano`

| Coluna | Descrição | Tipo | Unidade | Faixa válida | Aceita nulo |
|---|---|---|---|---|---|
| `ano` | Ano | inteiro | — | — | não |
| `quantidade` | Interrupções de 3 minutos ou mais | inteiro | interrupções | 0 ou mais | não |
| `quantidade_nao_programada` | As não programadas | inteiro | interrupções | 0 ou mais | não |

### `distribuidoras.json`, em `conjuntos_acima_do_limite_por_ano`

- **Granularidade:** um ano
- **Chave única:** `ano`

| Coluna | Descrição | Tipo | Unidade | Faixa válida | Aceita nulo |
|---|---|---|---|---|---|
| `acima_do_limite_de_dec` | Conjuntos com DEC acima do limite | inteiro | conjuntos | — | não |
| `acima_do_limite_de_fec` | Conjuntos com FEC acima do limite | inteiro | conjuntos | — | não |
| `ano` | Ano | inteiro | — | — | não |
| `ano_completo` | Se os 12 meses foram publicados | sim ou não | — | — | não |
| `conjuntos_com_limite` | Conjuntos com limite publicado no ano | inteiro | conjuntos | — | não |

### `distribuidoras.json`, em `compensacoes_por_ano`

- **Granularidade:** um ano
- **Chave única:** `ano`

| Coluna | Descrição | Tipo | Unidade | Faixa válida | Aceita nulo |
|---|---|---|---|---|---|
| `ano` | Ano | inteiro | — | — | não |
| `meses_com_dado` | Meses com valor publicado no ano | inteiro | meses | de 1 a 12 | não |
| `quantidade_de_compensacoes` | Compensações pagas por transgressão de limite | inteiro | compensações | — | não |
| `valor_pago_em_reais` | Valor pago em compensações | decimal | R$ | — | não |

### `distribuidoras.json`, em `meses_sem_interrupcoes_no_arquivo`

- **Granularidade:** um mês que falta no arquivo de uma distribuidora
- **Chave única:** `sigla_da_distribuidora`, `ano` e `mes`

| Coluna | Descrição | Tipo | Unidade | Faixa válida | Aceita nulo |
|---|---|---|---|---|---|
| `ano` | Ano | inteiro | — | — | não |
| `interrupcoes` | Quantidade de interrupções | inteiro | interrupções | 0 ou mais | não |
| `mes` | Mês | inteiro | — | de 1 a 12 | não |
| `sigla_da_distribuidora` | Sigla da distribuidora nos arquivos da ANEEL | texto | — | — | não |

### `distribuidoras.json`, em `autos_de_infracao`

- **Granularidade:** um auto de infração
- **Chave única:** `numero_do_auto`

| Coluna | Descrição | Tipo | Unidade | Faixa válida | Aceita nulo |
|---|---|---|---|---|---|
| `data_da_lavratura` | Data em que o auto foi lavrado | data | — | — | não |
| `enquadramento` | Enquadramento informado no auto | texto | — | — | não |
| `natureza_da_fiscalizacao` | Natureza da fiscalização | texto | — | — | não |
| `numero_do_auto` | Número do auto de infração | texto | — | — | não |
| `sigla_da_distribuidora` | Sigla da distribuidora nos arquivos da ANEEL | texto | — | — | não |
| `tipo_de_penalidade` | Tipo de penalidade | texto | — | — | não |
| `valor_apos_recursos_em_reais` | Valor depois dos recursos | decimal | R$ | — | sim |
| `valor_em_reais` | Valor da penalidade | decimal | R$ | — | sim |

### `clima_do_estado.json`

- **Granularidade:** o arquivo inteiro

| Coluna | Descrição | Tipo | Unidade | Faixa válida | Aceita nulo |
|---|---|---|---|---|---|
| `dias_sem_dado_so_com_a_estacao_mais_proxima` | Dias que ficariam sem dado sem as estações de reserva | inteiro | dias | — | não |
| `maior_distancia_da_estacao_mais_proxima_em_quilometros` | Maior distância entre um município e a estação mais próxima dele | inteiro | km | — | não |
| `quantidade_de_conjuntos` | Quantidade de conjuntos | inteiro | conjuntos | — | não |

### `clima_do_estado.json`, em `periodo`

- **Granularidade:** o período da comparação com o clima

| Coluna | Descrição | Tipo | Unidade | Faixa válida | Aceita nulo |
|---|---|---|---|---|---|
| `fim` | Último dia da comparação | data | — | — | não |
| `inicio` | Primeiro dia da comparação | data | — | — | não |

### `clima_do_estado.json`, em `estacoes`

- **Granularidade:** uma estação usada por algum município
- **Chave única:** `codigo_inmet`

| Coluna | Descrição | Tipo | Unidade | Faixa válida | Aceita nulo |
|---|---|---|---|---|---|
| `codigo_inmet` | Código da estação no INMET | texto | — | — | não |
| `dias_com_medicao` | Dias em que houve chuva e rajada medidas em ao menos 18 horas | inteiro | dias | — | não |
| `latitude` | Latitude | decimal | graus | — | não |
| `longitude` | Longitude | decimal | graus | — | não |
| `nome` | Nome | texto | — | — | não |
| `sigla_da_unidade_federativa` | Sigla do estado | texto | — | — | não |

### `clima_do_estado.json`, em `razao_por_metodo`

- **Granularidade:** uma forma de comparar clima severo e tempo bom
- **Chave única:** `comparacao` e `unidade`

| Coluna | Descrição | Tipo | Unidade | Faixa válida | Aceita nulo |
|---|---|---|---|---|---|
| `comparacao` | `agregada`, `conjunto` ou `conjunto_e_mes` | texto | — | — | não |
| `razao` | Interrupções por dia em clima severo divididas pelas de tempo bom | decimal | razão | — | não |
| `unidade` | O que conta como uma interrupção: `registro` ou `instante` de início | texto | — | — | não |

### `clima_do_estado.json`, em `sensibilidade`

- **Granularidade:** uma combinação de limiares
- **Chave única:** `chuva_em_milimetros_por_dia` e `rajada_em_quilometros_por_hora`

| Coluna | Descrição | Tipo | Unidade | Faixa válida | Aceita nulo |
|---|---|---|---|---|---|
| `chuva_em_milimetros_por_dia` | Limiar de chuva do dia | decimal | mm por dia | — | não |
| `dias_de_clima_severo` | Dias de clima severo | inteiro | dias | — | não |
| `dias_de_tempo_bom` | Dias de tempo bom | inteiro | dias | — | não |
| `dias_sem_dado` | Dias sem dado meteorológico | inteiro | dias | — | não |
| `interrupcoes_em_clima_severo` | Não programadas que começaram em clima severo | inteiro | interrupções | — | não |
| `interrupcoes_em_tempo_bom` | Não programadas que começaram em tempo bom | inteiro | interrupções | — | não |
| `interrupcoes_por_dia_em_clima_severo` | Média por dia de clima severo | decimal | interrupções por dia | — | sim |
| `interrupcoes_por_dia_em_tempo_bom` | Média por dia de tempo bom | decimal | interrupções por dia | — | sim |
| `limiares_em_uso` | Se é a combinação que o site usa | sim ou não | — | — | não |
| `percentual_em_tempo_bom` | Parte das não programadas que começaram em dia de tempo bom, entre os dias com medição | decimal | % | de 0 a 100 | sim |
| `rajada_em_quilometros_por_hora` | Limiar de rajada do dia | decimal | km/h | — | não |
| `razao_ajustada` | Razão com cada conjunto comparado com ele mesmo | decimal | razão | — | sim |
| `razao_entre_clima_severo_e_tempo_bom` | Razão com todas as interrupções somadas | decimal | razão | — | sim |

### `clima_do_estado.json`, em `sensibilidade_da_cobertura`

- **Granularidade:** uma cobertura mínima testada
- **Chave única:** `cobertura_minima`

| Coluna | Descrição | Tipo | Unidade | Faixa válida | Aceita nulo |
|---|---|---|---|---|---|
| `cobertura_minima` | Parte mínima dos dias medidos para um ano entrar | decimal | fração | de 0 a 1 | não |
| `pares_de_conjunto_e_ano` | Pares que cumprem a cobertura | inteiro | pares | — | não |
| `pares_de_municipio_e_ano` | Pares que cumprem a cobertura | inteiro | pares | — | não |
| `percentual_em_tempo_bom` | Parte das não programadas que começaram em dia de tempo bom, entre os dias com medição | decimal | % | de 0 a 100 | sim |
| `razao_ajustada` | Razão com cada conjunto comparado com ele mesmo | decimal | razão | — | sim |
| `razao_entre_clima_severo_e_tempo_bom` | Razão com todas as interrupções somadas | decimal | razão | — | sim |

### `metadados.json`

- **Granularidade:** o arquivo inteiro

| Coluna | Descrição | Tipo | Unidade | Faixa válida | Aceita nulo |
|---|---|---|---|---|---|
| `gerado_em` | Dia do processamento | data | — | — | não |
| `primeiro_ano` | Primeiro ano analisado | inteiro | — | — | não |
| `quantidade_de_municipios` | Municípios com página | inteiro | municípios | — | não |
| `sigla_da_unidade_federativa` | Sigla do estado | texto | — | — | não |

### `metadados.json`, em `distribuidoras`

- **Granularidade:** uma distribuidora
- **Chave única:** `cnpj`

| Coluna | Descrição | Tipo | Unidade | Faixa válida | Aceita nulo |
|---|---|---|---|---|---|
| `cnpj` | CNPJ da distribuidora | texto | — | — | não |
| `nome` | Nome | texto | — | — | não |
| `sigla` | Sigla da distribuidora nos arquivos da ANEEL | texto | — | — | não |

### `metadados.json`, em `limiares_de_clima`

- **Granularidade:** os limiares em uso

| Coluna | Descrição | Tipo | Unidade | Faixa válida | Aceita nulo |
|---|---|---|---|---|---|
| `chuva_em_milimetros_por_dia` | Limiar de chuva do dia | decimal | mm por dia | — | não |
| `cobertura_minima_por_ano` | Parte mínima dos dias medidos em uso | decimal | fração | de 0 a 1 | não |
| `minimo_de_horas_medidas_por_dia` | Horas medidas para um dia ter dado | inteiro | horas | de 0 a 24 | não |
| `rajada_em_quilometros_por_hora` | Limiar de rajada do dia | decimal | km/h | — | não |

### `metadados.json`, em `escolha_de_conjuntos`

- **Granularidade:** a regra em uso

| Coluna | Descrição | Tipo | Unidade | Faixa válida | Aceita nulo |
|---|---|---|---|---|---|
| `parcela_minima_das_interrupcoes` | Parcela que os conjuntos principais precisam somar | decimal | fração | de 0 a 1 | não |

### `metadados.json`, em `escolha_de_estacoes`

- **Granularidade:** a regra em uso

| Coluna | Descrição | Tipo | Unidade | Faixa válida | Aceita nulo |
|---|---|---|---|---|---|
| `distancia_maxima_em_quilometros` | Distância máxima de uma estação | decimal | km | — | não |
| `quantidade_maxima_por_municipio` | Máximo de estações consultadas | inteiro | estações | — | não |
| `unidades_federativas` | Estados de onde saem as estações | lista de textos | — | — | não |

### `metadados.json`, em `fontes` / `*`

- **Granularidade:** uma fonte: `interrupcoes`, `indicadores`, `municipios_dos_conjuntos`, `autos_de_infracao` ou `clima`

| Coluna | Descrição | Tipo | Unidade | Faixa válida | Aceita nulo |
|---|---|---|---|---|---|
| `atualizado_em` | Data do arquivo na fonte | data | — | — | não |

### `municipios/<município>.json`, em `municipio`

- **Granularidade:** o município da página

| Coluna | Descrição | Tipo | Unidade | Faixa válida | Aceita nulo |
|---|---|---|---|---|---|
| `codigo_ibge` | Código do município no IBGE | texto | — | 7 dígitos | não |
| `endereco_da_pagina` | Nome usado no endereço da página | texto | — | — | não |
| `nome` | Nome | texto | — | — | não |
| `populacao` | População no Censo 2022 | inteiro | pessoas | — | não |
| `sigla_da_unidade_federativa` | Sigla do estado | texto | — | — | não |

### `municipios/<município>.json`, em `conjuntos`

- **Granularidade:** um conjunto principal do município
- **Chave única:** `codigo_do_conjunto`

| Coluna | Descrição | Tipo | Unidade | Faixa válida | Aceita nulo |
|---|---|---|---|---|---|
| `codigo_do_conjunto` | Código do conjunto elétrico na ANEEL | inteiro | — | maior que 0 | não |
| `municipios_atendidos` | Nomes dos municípios que o conjunto atende | lista de textos | — | — | não |
| `nome_do_conjunto` | Nome do conjunto elétrico | texto | — | — | não |
| `parcela_das_interrupcoes` | Parte das interrupções do município registrada no conjunto, desde 2026 | decimal | fração | de 0 a 1 | não |
| `sigla_da_distribuidora` | Sigla da distribuidora nos arquivos da ANEEL | texto | — | — | não |

### `municipios/<município>.json`, em `conjuntos` / `indicadores_por_ano`

- **Granularidade:** um conjunto em um ano
- **Chave única:** conjunto e `ano`

| Coluna | Descrição | Tipo | Unidade | Faixa válida | Aceita nulo |
|---|---|---|---|---|---|
| `ano` | Ano | inteiro | — | — | não |
| `ano_completo` | Se os 12 meses foram publicados | sim ou não | — | — | não |
| `consumidores` | Consumidores do conjunto | inteiro | consumidores | 0 ou mais | sim |
| `dec` | Duração média das interrupções por consumidor no ano | decimal | horas | 0 ou mais | sim |
| `fec` | Quantidade média de interrupções por consumidor no ano | decimal | interrupções | 0 ou mais | sim |
| `limite_de_dec` | Limite de DEC do ano | decimal | horas | 0 ou mais | sim |
| `limite_de_fec` | Limite de FEC do ano | decimal | interrupções | 0 ou mais | sim |
| `meses_com_dado` | Meses com valor publicado no ano | inteiro | meses | de 1 a 12 | não |
| `razao_de_dec` | DEC dividido pelo limite; acima de 1 passou do limite | decimal | razão | 0 ou mais | sim |
| `razao_de_fec` | FEC dividido pelo limite; acima de 1 passou do limite | decimal | razão | 0 ou mais | sim |

### `municipios/<município>.json`, em `conjuntos` / `compensacoes_por_ano`

- **Granularidade:** um conjunto em um ano
- **Chave única:** conjunto e `ano`

| Coluna | Descrição | Tipo | Unidade | Faixa válida | Aceita nulo |
|---|---|---|---|---|---|
| `ano` | Ano | inteiro | — | — | não |
| `meses_com_dado` | Meses com valor publicado no ano | inteiro | meses | de 1 a 12 | não |
| `quantidade_de_compensacoes` | Compensações pagas por transgressão de limite | inteiro | compensações | — | não |
| `valor_pago_em_reais` | Valor pago em compensações | decimal | R$ | — | não |

### `municipios/<município>.json`, em `conjuntos_antecessores`

- **Granularidade:** um conjunto extinto que atendia o município antes dos atuais
- **Chave única:** `codigo_do_conjunto`

| Coluna | Descrição | Tipo | Unidade | Faixa válida | Aceita nulo |
|---|---|---|---|---|---|
| `codigo_do_conjunto` | Código do conjunto elétrico na ANEEL | inteiro | — | maior que 0 | não |
| `municipios_atendidos` | Nomes dos municípios que o conjunto atende | lista de textos | — | — | não |
| `nome_do_conjunto` | Nome do conjunto elétrico | texto | — | — | não |
| `sigla_da_distribuidora` | Sigla da distribuidora nos arquivos da ANEEL | texto | — | — | não |
| `ultimo_dia_com_dados` | Último dia do conjunto extinto | data | — | — | não |

### `municipios/<município>.json`, em `conjuntos_antecessores` / `indicadores_por_ano`

- **Granularidade:** um conjunto em um ano
- **Chave única:** conjunto e `ano`

| Coluna | Descrição | Tipo | Unidade | Faixa válida | Aceita nulo |
|---|---|---|---|---|---|
| `ano` | Ano | inteiro | — | — | não |
| `ano_completo` | Se os 12 meses foram publicados | sim ou não | — | — | não |
| `consumidores` | Consumidores do conjunto | inteiro | consumidores | 0 ou mais | sim |
| `dec` | Duração média das interrupções por consumidor no ano | decimal | horas | 0 ou mais | sim |
| `fec` | Quantidade média de interrupções por consumidor no ano | decimal | interrupções | 0 ou mais | sim |
| `limite_de_dec` | Limite de DEC do ano | decimal | horas | 0 ou mais | sim |
| `limite_de_fec` | Limite de FEC do ano | decimal | interrupções | 0 ou mais | sim |
| `meses_com_dado` | Meses com valor publicado no ano | inteiro | meses | de 1 a 12 | não |
| `razao_de_dec` | DEC dividido pelo limite; acima de 1 passou do limite | decimal | razão | 0 ou mais | sim |
| `razao_de_fec` | FEC dividido pelo limite; acima de 1 passou do limite | decimal | razão | 0 ou mais | sim |

### `municipios/<município>.json`, em `conjuntos_antecessores` / `compensacoes_por_ano`

- **Granularidade:** um conjunto em um ano
- **Chave única:** conjunto e `ano`

| Coluna | Descrição | Tipo | Unidade | Faixa válida | Aceita nulo |
|---|---|---|---|---|---|
| `ano` | Ano | inteiro | — | — | não |
| `meses_com_dado` | Meses com valor publicado no ano | inteiro | meses | de 1 a 12 | não |
| `quantidade_de_compensacoes` | Compensações pagas por transgressão de limite | inteiro | compensações | — | não |
| `valor_pago_em_reais` | Valor pago em compensações | decimal | R$ | — | não |

### `municipios/<município>.json`, em `estacoes_meteorologicas`

- **Granularidade:** uma estação usada pelo município, da mais próxima para a mais distante
- **Chave única:** `codigo_inmet`

| Coluna | Descrição | Tipo | Unidade | Faixa válida | Aceita nulo |
|---|---|---|---|---|---|
| `codigo_inmet` | Código da estação no INMET | texto | — | — | não |
| `dias_usados` | Dias em que a medição desta estação valeu | inteiro | dias | — | não |
| `distancia_em_quilometros` | Distância do centro do município à estação | decimal | km | até 100 | não |
| `nome` | Nome | texto | — | — | não |
| `sigla_da_unidade_federativa` | Sigla do estado | texto | — | — | não |

### `municipios/<município>.json`, em `indicadores_do_mapa`

- **Granularidade:** um ano
- **Chave única:** `ano`

| Coluna | Descrição | Tipo | Unidade | Faixa válida | Aceita nulo |
|---|---|---|---|---|---|
| `ano` | Ano | inteiro | — | — | não |
| `interrupcoes_por_mil_unidades_consumidoras` | Interrupções do ano por mil unidades consumidoras dos conjuntos | decimal | interrupções por mil unidades | 0 ou mais | sim |
| `mediana_de_restabelecimento_em_minutos` | Mediana da duração das não programadas | decimal | minutos | 3 ou mais | sim |
| `percentual_em_tempo_bom` | Parte das não programadas que começaram em dia de tempo bom, entre os dias com medição | decimal | % | de 0 a 100 | sim |

### `municipios/<município>.json`, em `interrupcoes` / `por_ano`

- **Granularidade:** um ano
- **Chave única:** `ano`

| Coluna | Descrição | Tipo | Unidade | Faixa válida | Aceita nulo |
|---|---|---|---|---|---|
| `ano` | Ano | inteiro | — | — | não |
| `mediana_de_restabelecimento_em_minutos` | Mediana da duração das não programadas | decimal | minutos | 3 ou mais | sim |
| `quantidade` | Interrupções de 3 minutos ou mais | inteiro | interrupções | 0 ou mais | não |
| `quantidade_nao_programada` | As não programadas | inteiro | interrupções | 0 ou mais | não |
| `quantidade_programada` | As programadas | inteiro | interrupções | 0 ou mais | não |
| `unidades_consumidoras_atingidas` | Unidades consumidoras atingidas; ausente na fonte vira 0 | inteiro | unidades | 0 ou mais | não |

### `municipios/<município>.json`, em `interrupcoes` / `por_causa`

- **Granularidade:** uma causa em um ano
- **Chave única:** `ano` e `causa`

| Coluna | Descrição | Tipo | Unidade | Faixa válida | Aceita nulo |
|---|---|---|---|---|---|
| `ano` | Ano | inteiro | — | — | não |
| `causa` | Categoria de causa informada pela distribuidora | texto | — | — | não |
| `quantidade` | Interrupções de 3 minutos ou mais | inteiro | interrupções | 0 ou mais | não |

### `municipios/<município>.json`, em `interrupcoes` / `por_faixa_de_duracao`

- **Granularidade:** uma faixa de duração em um ano
- **Chave única:** `ano` e `faixa`

| Coluna | Descrição | Tipo | Unidade | Faixa válida | Aceita nulo |
|---|---|---|---|---|---|
| `ano` | Ano | inteiro | — | — | não |
| `faixa` | Faixa de duração | texto | — | — | não |
| `quantidade` | Interrupções de 3 minutos ou mais | inteiro | interrupções | 0 ou mais | não |

### `municipios/<município>.json`, em `clima`

- **Granularidade:** o município da página

| Coluna | Descrição | Tipo | Unidade | Faixa válida | Aceita nulo |
|---|---|---|---|---|---|
| `dias_sem_dado_so_com_a_estacao_mais_proxima` | Dias que ficariam sem dado sem as estações de reserva | inteiro | dias | — | não |

### `municipios/<município>.json`, em `clima` / `periodo`

- **Granularidade:** o período da comparação com o clima

| Coluna | Descrição | Tipo | Unidade | Faixa válida | Aceita nulo |
|---|---|---|---|---|---|
| `fim` | Último dia da comparação | data | — | — | não |
| `inicio` | Primeiro dia da comparação | data | — | — | não |

### `municipios/<município>.json`, em `clima` / `cobertura_por_ano`

- **Granularidade:** um ano
- **Chave única:** `ano`

| Coluna | Descrição | Tipo | Unidade | Faixa válida | Aceita nulo |
|---|---|---|---|---|---|
| `ano` | Ano | inteiro | — | — | não |
| `cobertura` | Dias com medição divididos pelos considerados | decimal | fração | de 0 a 1 | sim |
| `dias_com_medicao` | Dias em que houve chuva e rajada medidas em ao menos 18 horas | inteiro | dias | — | não |
| `dias_considerados` | Dias do ano no período e sem mês ausente | inteiro | dias | — | não |
| `entra_na_comparacao` | Se a cobertura chega ao mínimo em uso | sim ou não | — | — | não |

### `municipios/<município>.json`, em `clima` / `resumo`

- **Granularidade:** um tipo de dia
- **Chave única:** `tipo_de_dia`

| Coluna | Descrição | Tipo | Unidade | Faixa válida | Aceita nulo |
|---|---|---|---|---|---|
| `dias` | Dias desse tipo | inteiro | dias | 0 ou mais | não |
| `interrupcoes` | Quantidade de interrupções | inteiro | interrupções | 0 ou mais | não |
| `interrupcoes_por_dia` | Média por dia | decimal | interrupções por dia | — | sim |
| `mediana_de_restabelecimento_em_minutos` | Mediana da duração das não programadas | decimal | minutos | 3 ou mais | sim |
| `tipo_de_dia` | `clima_severo`, `tempo_bom` ou `sem_dado_meteorologico` | texto | — | — | não |
| `unidades_consumidoras_atingidas` | Unidades consumidoras atingidas; ausente na fonte vira 0 | inteiro | unidades | 0 ou mais | não |
| `unidades_consumidoras_atingidas_por_dia` | Média por dia | decimal | unidades por dia | — | sim |

### `municipios/<município>.json`, em `clima` / `resumo_por_ano`

- **Granularidade:** um tipo de dia em um ano
- **Chave única:** `ano` e `tipo_de_dia`

| Coluna | Descrição | Tipo | Unidade | Faixa válida | Aceita nulo |
|---|---|---|---|---|---|
| `ano` | Ano | inteiro | — | — | não |
| `dias` | Dias desse tipo | inteiro | dias | 0 ou mais | não |
| `interrupcoes` | Quantidade de interrupções | inteiro | interrupções | 0 ou mais | não |
| `interrupcoes_por_dia` | Média por dia | decimal | interrupções por dia | — | sim |
| `mediana_de_restabelecimento_em_minutos` | Mediana da duração das não programadas | decimal | minutos | 3 ou mais | sim |
| `tipo_de_dia` | `clima_severo`, `tempo_bom` ou `sem_dado_meteorologico` | texto | — | — | não |
| `unidades_consumidoras_atingidas` | Unidades consumidoras atingidas; ausente na fonte vira 0 | inteiro | unidades | 0 ou mais | não |
| `unidades_consumidoras_atingidas_por_dia` | Média por dia | decimal | unidades por dia | — | sim |

### `municipios/<município>.json`, em `clima` / `sensibilidade`

- **Granularidade:** uma combinação de limiares
- **Chave única:** `chuva_em_milimetros_por_dia` e `rajada_em_quilometros_por_hora`

| Coluna | Descrição | Tipo | Unidade | Faixa válida | Aceita nulo |
|---|---|---|---|---|---|
| `chuva_em_milimetros_por_dia` | Limiar de chuva do dia | decimal | mm por dia | — | não |
| `dias_de_clima_severo` | Dias de clima severo | inteiro | dias | — | não |
| `dias_de_tempo_bom` | Dias de tempo bom | inteiro | dias | — | não |
| `dias_sem_dado` | Dias sem dado meteorológico | inteiro | dias | — | não |
| `interrupcoes_em_clima_severo` | Não programadas que começaram em clima severo | inteiro | interrupções | — | não |
| `interrupcoes_em_tempo_bom` | Não programadas que começaram em tempo bom | inteiro | interrupções | — | não |
| `interrupcoes_por_dia_em_clima_severo` | Média por dia de clima severo | decimal | interrupções por dia | — | sim |
| `interrupcoes_por_dia_em_tempo_bom` | Média por dia de tempo bom | decimal | interrupções por dia | — | sim |
| `limiares_em_uso` | Se é a combinação que o site usa | sim ou não | — | — | não |
| `percentual_em_tempo_bom` | Parte das não programadas que começaram em dia de tempo bom, entre os dias com medição | decimal | % | de 0 a 100 | sim |
| `rajada_em_quilometros_por_hora` | Limiar de rajada do dia | decimal | km/h | — | não |
| `razao_ajustada` | Razão com cada conjunto comparado com ele mesmo | decimal | razão | — | sim |
| `razao_entre_clima_severo_e_tempo_bom` | Razão com todas as interrupções somadas | decimal | razão | — | sim |

### `municipios/<município>.json`, em `clima` / `dias_com_mais_interrupcoes`

- **Granularidade:** um dos 10 dias com mais interrupções
- **Chave única:** `data`

| Coluna | Descrição | Tipo | Unidade | Faixa válida | Aceita nulo |
|---|---|---|---|---|---|
| `chuva_em_milimetros` | Chuva no intervalo | decimal | mm | — | sim |
| `codigo_da_estacao` | Estação cuja medição valeu no dia | texto | — | — | sim |
| `data` | Dia, em horário local | data | — | — | não |
| `interrupcoes` | Quantidade de interrupções | inteiro | interrupções | 0 ou mais | não |
| `rajada_maxima_em_quilometros_por_hora` | Maior rajada do dia | decimal | km/h | — | sim |
| `tipo_de_dia` | `clima_severo`, `tempo_bom` ou `sem_dado_meteorologico` | texto | — | — | não |
