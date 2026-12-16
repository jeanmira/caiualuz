# Modelo de dados

As tabelas que o pipeline monta e como elas se ligam. Os diagramas saem dos
esquemas e das classes do código, com `python -m scripts.dicionario_de_dados`, e um
teste falha se eles ficarem diferentes. Cada coluna está descrita no
[dicionário](dicionario.md), e o caminho dos dados, no [fluxo](fluxo.md).

<!-- diagrama gerado: início -->

### Rede elétrica, interrupções e indicadores

```mermaid
erDiagram
    DISTRIBUIDORA ||--o{ CONJUNTO : "opera"
    CONJUNTO ||--|{ LIGACAO_CONJUNTO_MUNICIPIO : "atende"
    MUNICIPIO ||--|{ LIGACAO_CONJUNTO_MUNICIPIO : "é atendido por"
    MUNICIPIO ||--|{ PARCELA_DO_CONJUNTO : "divide as interrupções em"
    CONJUNTO ||--o{ PARCELA_DO_CONJUNTO : "pesa em"
    CONJUNTO ||--o{ INTERRUPCAO : "registra"
    MUNICIPIO |o--o{ INTERRUPCAO : "aparece em, desde 2026"
    CONJUNTO ||--|{ INDICADOR_MENSAL : "tem apurado"
    CONJUNTO ||--o{ LIMITE : "tem fixado"
    CONJUNTO ||--|{ INDICADOR_ANUAL : "soma em"
    CONJUNTO ||--o| RANKING : "ocupa posição em"
    DISTRIBUIDORA {
        texto cnpj PK
        texto sigla
        texto nome
    }
    CONJUNTO {
        inteiro codigo_do_conjunto PK
        inteiro cnpj_da_distribuidora FK
        texto nome_do_conjunto
        data inicio_do_conjunto
        data fim_do_conjunto
    }
    MUNICIPIO {
        texto codigo_ibge PK
        texto nome
        texto endereco_da_pagina
    }
    LIGACAO_CONJUNTO_MUNICIPIO {
        inteiro codigo_do_conjunto PK,FK
        texto codigo_ibge_do_municipio PK,FK
    }
    PARCELA_DO_CONJUNTO {
        texto codigo_ibge_do_municipio PK,FK
        inteiro codigo_do_conjunto PK,FK
        inteiro interrupcoes
        decimal parcela
    }
    INTERRUPCAO {
        inteiro codigo_do_conjunto FK
        inteiro cnpj_da_distribuidora FK
        texto codigo_ibge_do_municipio FK
        data_hora inicio
        data_hora fim
        decimal duracao_em_minutos
        booleano programada
        texto causa
        inteiro unidades_consumidoras_atingidas
        booleano entra_na_contagem
    }
    INDICADOR_MENSAL {
        inteiro codigo_do_conjunto PK,FK
        texto indicador PK
        inteiro ano PK
        inteiro mes PK
        decimal valor
    }
    LIMITE {
        inteiro codigo_do_conjunto PK,FK
        texto indicador PK
        inteiro ano PK
        decimal limite
    }
    INDICADOR_ANUAL {
        inteiro codigo_do_conjunto PK,FK
        inteiro ano PK
        decimal dec
        decimal fec
        decimal limite_de_dec
        decimal limite_de_fec
        decimal razao_de_dec
        decimal razao_de_fec
        booleano ano_completo
    }
    RANKING {
        inteiro codigo_do_conjunto PK,FK
        inteiro posicao
        decimal dec
        decimal limite_de_dec
        decimal razao_de_dec
    }
```

### Clima

```mermaid
erDiagram
    MUNICIPIO ||--|{ ESTACAO_DO_MUNICIPIO : "consulta"
    ESTACAO ||--o{ ESTACAO_DO_MUNICIPIO : "é consultada em"
    ESTACAO ||--o{ MEDICAO_HORARIA : "mede"
    ESTACAO ||--o{ CLIMA_DIARIO : "resume em"
    CLIMA_DIARIO |o--o{ DIA_CLASSIFICADO : "classifica"
    MUNICIPIO }|--|{ DIA_CLASSIFICADO : "usa, pelas suas estações"
    MUNICIPIO {
        texto codigo_ibge PK
        texto nome
        texto endereco_da_pagina
    }
    ESTACAO {
        texto codigo_inmet PK
        texto nome
        decimal latitude
        decimal longitude
        texto sigla_da_unidade_federativa
    }
    ESTACAO_DO_MUNICIPIO {
        texto codigo_ibge PK,FK
        texto codigo_inmet PK,FK
        decimal distancia_em_quilometros
    }
    MEDICAO_HORARIA {
        texto codigo_inmet PK,FK
        data_hora instante_em_utc PK
        decimal chuva_em_milimetros
        decimal rajada_em_metros_por_segundo
    }
    CLIMA_DIARIO {
        texto codigo_inmet PK,FK
        data data PK
        decimal chuva_em_milimetros
        decimal rajada_maxima_em_quilometros_por_hora
        inteiro horas_medidas
    }
    DIA_CLASSIFICADO {
        texto estacoes_do_municipio PK
        data data PK
        texto tipo_de_dia
        texto codigo_da_estacao FK
    }
```

### O que cada página de município publica por ano

```mermaid
erDiagram
    MUNICIPIO ||--|{ PAGINA_POR_ANO : "publica"
    MUNICIPIO ||--o{ PAGINA_CLIMA_POR_ANO : "publica"
    MUNICIPIO ||--|{ PAGINA_COBERTURA_POR_ANO : "publica"
    MUNICIPIO {
        texto codigo_ibge PK
        texto nome
        texto endereco_da_pagina
    }
    PAGINA_POR_ANO {
        texto codigo_ibge PK,FK
        inteiro ano PK
        inteiro quantidade
        inteiro quantidade_nao_programada
        decimal mediana_de_restabelecimento_em_minutos
    }
    PAGINA_CLIMA_POR_ANO {
        texto codigo_ibge PK,FK
        inteiro ano PK
        texto tipo_de_dia PK
        inteiro dias
        inteiro interrupcoes
    }
    PAGINA_COBERTURA_POR_ANO {
        texto codigo_ibge PK,FK
        inteiro ano PK
        inteiro dias_com_medicao
        inteiro dias_considerados
        decimal cobertura
        booleano entra_na_comparacao
    }
```

<!-- diagrama gerado: fim -->

`PK` marca a chave e `FK` a ligação com outra entidade. Os nomes das entidades
são dos diagramas; a tabela de cada uma está na lista abaixo. O projeto não usa um
banco relacional: as tabelas vivem em memória durante o processamento, e as
ligações são junções feitas pelo código.

## Como ler as ligações

- **Conjunto e município, N:N.** Um conjunto atende vários municípios, e um
  município é atendido por vários conjuntos. `LIGACAO_CONJUNTO_MUNICIPIO` é a
  tabela de ligação, publicada pela ANEEL.
- **Vigência dos conjuntos.** O arquivo da ligação não traz datas. A vigência fica
  em `CONJUNTO`: `inicio_do_conjunto` e `fim_do_conjunto` vêm dos meses com DEC
  publicado. Nos dados de dezembro de 2026, 29 dos 194 conjuntos do estado começam
  em janeiro de 2022, e 27 terminam em dezembro de 2021. A ligação ainda lista os
  extintos, e é por ela que os anos até 2021 chegam aos municípios que só têm
  conjuntos novos.
- **O peso de cada conjunto.** `PARCELA_DO_CONJUNTO` diz quanto das interrupções do
  município foi registrado em cada conjunto. Ela só existe a partir de 2026, quando
  os arquivos passaram a informar o município, e define os conjuntos principais de
  cada página.
- **Interrupção sem chave única.** Nem o identificador da distribuidora é único na
  fonte; por isso `INTERRUPCAO` não tem `PK` (veja os
  [esquemas](../verificacao/esquemas.md)). O município é opcional: só aparece de
  2026 em diante.
- **Município e estação, N:N.** `ESTACAO_DO_MUNICIPIO` guarda até 3 estações por
  município, com a distância.
- **Dia classificado.** Vale para uma combinação de estações, e não para um
  município. Municípios que consultam as mesmas estações, na mesma ordem, usam os
  mesmos dias. Em `codigo_da_estacao` fica a estação cuja medição valeu no dia.
- **Colunas fora da tabela.** Em `MEDICAO_HORARIA`, `CLIMA_DIARIO`,
  `DIA_CLASSIFICADO` e nas entidades `PAGINA_...`, a estação ou o município é a
  chave com que o código guarda a tabela ou o nome do arquivo JSON, e não uma
  coluna.

## Entidade e tabela

| Entidade | Tabela no dicionário |
|---|---|
| `DISTRIBUIDORA` | Distribuidoras |
| `CONJUNTO` | Conjuntos elétricos |
| `MUNICIPIO` | Municípios |
| `LIGACAO_CONJUNTO_MUNICIPIO` | Ligação entre conjuntos e municípios |
| `PARCELA_DO_CONJUNTO` | Parcela das interrupções de cada conjunto no município |
| `INTERRUPCAO` | Interrupções do período |
| `INDICADOR_MENSAL`, `LIMITE`, `INDICADOR_ANUAL` | Indicadores mensais, Limites de DEC e FEC, Indicadores anuais |
| `ESTACAO`, `ESTACAO_DO_MUNICIPIO` | Estações meteorológicas, Estações de cada município |
| `MEDICAO_HORARIA`, `CLIMA_DIARIO`, `DIA_CLASSIFICADO` | Medições horárias, Clima diário de uma estação, Dias classificados |
| `RANKING` | Ranking dos conjuntos |
| `PAGINA_POR_ANO`, `PAGINA_CLIMA_POR_ANO`, `PAGINA_COBERTURA_POR_ANO` | JSON de cada município: interrupções por ano, resumo do clima por ano e cobertura por ano |

O dicionário traz também as demais tabelas dos JSON, que não estão nos diagramas.
