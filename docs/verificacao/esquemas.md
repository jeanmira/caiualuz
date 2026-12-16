# Esquemas das tabelas do pipeline

Cada tabela do pipeline tem um esquema [Pandera](https://pandera.readthedocs.io/)
em `src/caiualuz/esquemas.py`. A validação roda em toda execução do pipeline
(`python -m caiualuz processar`, inclusive na atualização semanal da integração
contínua) e para o processamento na primeira tabela que não seguir o seu
esquema, com a lista das regras violadas. Os testes em `tests/test_esquemas.py`
conferem cada regra, e um deles valida o ranking publicado em `data/processed`
a cada push.

As regras foram conferidas nos arquivos reais antes de entrarem: com todas
elas, o pipeline processa os brutos de 14/12/2026 e grava os mesmos 405
arquivos, idênticos byte a byte aos publicados. Uma regra que reprovasse dado
válido seria um erro tão grave quanto deixar passar dado errado.

## Exemplo de mensagem

```
A tabela 'interrupções do período' não segue o esquema (2 regra(s) violada(s)):
- inicio: precisa estar entre 2020-01-01 00:00:00 e 2026-11-01 00:00:00 (1 linha(s); primeiro valor Timestamp('2019-12-31 23:00:00'); primeira linha 0)
- duracao_em_minutos: precisa ser maior ou igual a 0 (1 linha(s); primeiro valor -1.0; primeira linha 0)
```

## Bruto

Na tabela bruta quase tudo ainda é texto. O esquema confere que as colunas
que o pipeline lê existem e que o código do conjunto está preenchido; tipo e
faixa de cada valor são conferidos depois da limpeza.

| Tabela | Onde é validada | Colunas obrigatórias |
|---|---|---|
| Interrupções, formato até 2025 | `limpeza/interrupcoes.py`, ao ler cada arquivo anual | `NumCPFCNPJ`, `IdeConjuntoUnidadeConsumidora` (preenchida), `NumOrdemInterrupcao`, `DscConjuntoUnidadeConsumidora`, `DatInicioInterrupcao`, `DatFimInterrupcao`, `DscTipoInterrupcao`, `DscFatoGeradorInterrupcao`, `IdeMotivoInterrupcao`, `NumUnidadeConsumidora` |
| Interrupções, formato a partir de 2026 | idem | `NumCNPJDistribuidora`, `CodConjUnidadeConsumidora` (preenchida), `CodInterrupcao`, `DscConjuntoUnidadeConsumidora`, `CodMunicipioIBGE`, `DatInicioInterrupcao`, `DatFimInterrupcao`, `DscFatoGeradorTipo`, `DscFatoGeradorCausa`, `DscMotivoExpurgo`, `QtdConsumidoresAfetados` |
| Indicadores mensais (DEC, FEC, consumidores) | `limpeza/indicadores.py` | `NumCNPJ`, `IdeConjUndConsumidoras` (preenchida), `DscConjUndConsumidoras`, `SigIndicador`, `AnoIndice`, `NumPeriodoIndice`, `VlrIndiceEnviado`, `DatGeracaoConjuntoDados` |
| Limites de DEC e FEC | `limpeza/limites.py` | `NumCNPJ`, `IdeConjUndConsumidoras` (preenchida), `SigIndicador`, `AnoLimiteQualidade`, `VlrLimite` |

## Limpo

| Tabela | Chave única | Faixas e tipos | Regras entre colunas |
|---|---|---|---|
| Interrupções padronizadas de um arquivo anual (`limpeza/interrupcoes.py`) | — (veja a nota) | conjunto inteiro ≥ 0; duração finita ≥ 0 minutos; unidades atingidas inteiras ≥ 0; código IBGE com 7 dígitos e código de estado existente, ou ausente; início e fim como data e hora | fim não antes do início; duração = fim − início (proteção contra regressão); só entra na contagem a interrupção de 3 minutos ou mais |
| Interrupções do período (`leitura.py`, depois do filtro dos conjuntos do estado) | — (veja a nota) | as mesmas, com conjunto > 0 e início obrigatório entre 1º/1 do primeiro ano configurado e o dia em que a ANEEL gerou o arquivo mais recente | as mesmas |
| Indicadores mensais (`limpeza/indicadores.py`) | conjunto, indicador, ano e mês | CNPJ e conjunto > 0; ano ≥ 1978; mês de 1 a 12; valor ≥ 0 ou ausente | — |
| Limites (`limpeza/limites.py`) | conjunto, indicador e ano | conjunto > 0; ano ≥ 1978; limite ≥ 0 ou ausente | — |
| Ligação entre conjuntos e municípios (`limpeza/municipios.py`) | conjunto e município | conjunto > 0; código IBGE com 7 dígitos e código de estado existente | — |
| Medições horárias do INMET (`limpeza/clima.py`) | — | instante como data e hora em UTC; chuva e rajada ≥ 0 ou ausentes | — |
| Clima diário de uma estação (`limpeza/clima.py`) | data | chuva e rajada ≥ 0 ou ausentes; horas medidas de 0 a 24 | — |

## Agregado

| Tabela | Chave única | Faixas e tipos | Regras entre colunas |
|---|---|---|---|
| Parcela de cada conjunto no município (`juncao/conjuntos_principais.py`) | município e conjunto | interrupções > 0; parcela de 0 a 1 | as parcelas de cada município somam 1 |
| Dias classificados (`clima_dos_municipios.py`, com os limiares em uso) | data | um dos três tipos de dia; chuva e rajada ≥ 0 ou ausentes | — |
| Indicadores anuais (`metricas/indicadores_anuais.py`) | conjunto e ano | DEC, FEC, limites, razões e consumidores ≥ 0 ou ausentes; meses com dado de 1 a 12 | ano completo se e só se tem 12 meses; razão = apurado ÷ limite (ausente quando não há limite positivo) |
| Ranking dos conjuntos (`pipeline.py`) | posição; conjunto | DEC ≥ 0; limite de DEC > 0; razão ≥ 0 | posições 1, 2, 3... sem falhas |

## Decisões e o que os dados mostraram

- **Chave das interrupções.** Nem o identificador da interrupção, nem a
  combinação de identificador, conjunto, início e fim é única na fonte: nas
  distribuidoras do recorte, depois de removidas as linhas iguais em todas as
  colunas, essa combinação ainda se repete 867 vezes em 2020 e 1.303 vezes em
  2025 (nenhuma em 2026). A natureza dessas repetições é investigada no
  relatório de verificação. A linha inteira já é deduplicada pela
  padronização logo antes da validação; conferi-la de novo custaria segundos
  e memória em cada arquivo anual sem nunca reprovar, por isso o esquema não
  declara chave para as interrupções.
- **Depois da padronização, o identificador sai** para economizar memória
  (`compactar_interrupcoes`). Interrupções diferentes com os mesmos horários,
  causa e unidades passam então a parecer iguais (cerca de 72 mil linhas no
  período); elas não são duplicatas, e por isso a tabela do período não tem
  chave única.
- **Código de conjunto 0.** O arquivo de 2026 traz 49 interrupções da Copel
  Distribuição (CNPJ 04.368.898/0001-06) com código de conjunto 0, cada uma
  com uma unidade consumidora. Não há como atribuí-las a um conjunto: o
  esquema do arquivo anual as aceita, elas saem no filtro dos conjuntos do
  estado, e a tabela do período exige código positivo.
- **Códigos IBGE de outros estados** (SP, SC, MG) aparecem no arquivo de 2026
  em pares conjunto–município do Paraná. Eles têm formato válido e são
  mantidos como publicados (veja a metodologia); o esquema só reprova código
  com formato impossível.
- **Durações longas.** Há interrupções de mais de 30 dias em 2026 (a maior,
  de 1.779 dias). O esquema não impõe teto: elas são mantidas e declaradas na
  metodologia.
- **Ano mínimo 1978.** DEC e FEC existem desde a Portaria nº 46/1978 do
  DNAEE; o arquivo de limites traz anos de 1990 a 2032.
- **Sem conversão automática de tipo.** O Pandera converteria 2020,7 em 2020
  sem avisar. Uma coluna toda vazia (um ano sem limite publicado, um período
  sem um sensor) chega do pandas como texto; a conversão para número é feita
  de forma explícita na limpeza, e o esquema confere o tipo sem convertê-lo.
- **Números finitos.** As colunas de valor real recusam infinito, que viria
  de uma divisão por zero ou do texto "inf" e chegaria ao site como número.
- **Fim do período.** O início de cada interrupção precisa ser anterior ao
  dia seguinte à geração do arquivo mais recente: os arquivos trazem
  interrupções apuradas, já ocorridas. Se a ANEEL passasse a publicar
  interrupções programadas para depois da geração, a validação pararia o
  pipeline, e a regra precisaria ser revista. Uma data de geração ilegível
  também para o pipeline, com mensagem própria.
