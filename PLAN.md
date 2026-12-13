# Plano do projeto cadealuz

Nome provisório. O nome aparece em um único lugar por camada
(`pyproject.toml`, `site/src/configuracao_do_site.ts`), para ser trocado com facilidade.

Investigação das fontes feita em 13/12/2026. Todas as colunas abaixo foram lidas
diretamente dos arquivos publicados, não de documentação de terceiros.

## 1. Fontes confirmadas

### 1.1 ANEEL — Portal de Dados Abertos (API CKAN)

- API: `https://dadosabertos.aneel.gov.br/api/3/action/package_show?id=<conjunto>`
- Licença de todos os conjuntos usados: **Open Database License (ODbL)**. Exige
  atribuição e que bases derivadas publicadas mantenham a mesma licença.
- Identificação da distribuidora: CNPJ `04368898000106`, sigla `COPEL-DIS`.

| Conjunto (slug CKAN) | Recurso | Formato | Uso |
|---|---|---|---|
| `indicadores-coletivos-de-continuidade-dec-e-fec` | `indicadores-continuidade-coletivos-2020-2029.parquet` | Parquet, 50 MB | DEC e FEC apurados, mensais, por conjunto |
| idem | `indicadores-continuidade-coletivos-limite` | CSV, 42 MB | Limites anuais de DEC e FEC por conjunto |
| idem | `indicadores-continuidade-coletivos-compensacao-2020-2029.parquet` | Parquet, 99 MB | Compensações pagas por violação de limites individuais |
| idem | `dominio-indicadores-indqual` | CSV, 46 kB | Descrição de cada sigla de indicador |
| `indqual-municipio` | `indqual-municipio` | CSV, 2 MB | Ligação conjunto elétrico ↔ município (código IBGE) |
| `interrupcoes-de-energia-eletrica-nas-redes-de-distribuicao` | `interrupcoes-energia-eletrica-<ano>.parquet` | Parquet, 190–425 MB por ano | Interrupções por evento |
| `auto-de-infracao` | `auto-infracao.csv` | CSV, 0,7 MB | Autos de infração (penalidades) |

**Indicadores apurados e compensações** (mesmo esquema):
`DatGeracaoConjuntoDados`, `SigAgente`, `NumCNPJ`, `IdeConjUndConsumidoras`,
`DscConjUndConsumidoras`, `SigIndicador`, `AnoIndice`, `NumPeriodoIndice` (mês),
`VlrIndiceEnviado`.

- Siglas usadas dos apurados: `DEC`, `FEC`, `NumCon` e as parcelas `DECXP`, `DECXN`,
  `DECIP`, `DECIND`, `DECINE`, `DECINC`, `DECINO` (e equivalentes `FEC*`).
- Siglas usadas das compensações: `PGUC*` (valor pago a unidades consumidoras) e
  `QTUC*` (quantidade de unidades compensadas), por faixa de tensão e localização.
- Cobertura COPEL-DIS: 2020 a setembro/2026, 154 a 157 conjuntos por ano.

**Limites**: `SigAgente`, `NumCNPJ`, `IdeConjUndConsumidoras`,
`DscConjUndConsumidoras`, `SigIndicador` (DEC ou FEC), `AnoLimiteQualidade`,
`VlrLimite` (texto com vírgula decimal).

**Ligação conjunto ↔ município**: `IdeConjUnidConsumidoras`, `CodMunicipio`,
`NomMunicipio`, `SigUF`.

**Interrupções** — há dois esquemas, e o código identifica qual é pelas colunas:

- Até 2025: `IdeConjuntoUnidadeConsumidora`, `DscConjuntoUnidadeConsumidora`,
  `DscAlimentadorSubestacao`, `DscSubestacaoDistribuicao`, `NumOrdemInterrupcao`,
  `DscTipoInterrupcao`, `IdeMotivoInterrupcao` (código de expurgo, 0 = sem expurgo),
  `DatInicioInterrupcao`, `DatFimInterrupcao`, `DscFatoGeradorInterrupcao`,
  `NumNivelTensao`, `NumUnidadeConsumidora` (unidades atingidas),
  `NumConsumidorConjunto`, `NumAno`, `NomAgenteRegulado`, `SigAgente`, `NumCPFCNPJ`.
  Não traz o município, só o conjunto.
- A partir de 2026: `NumCNPJDistribuidora`, `CodMunicipioIBGE`, `CodInterrupcao`,
  `CodEvento`, `CodConjUnidadeConsumidora`, `DscConjuntoUnidadeConsumidora`,
  `DscLocalizacaoInterrupcao` (urbana/rural), `DscMotivoExpurgo`,
  `DatInicioInterrupcao`, `DatFimInterrupcao`, `DscFatoGeradorOrigem`,
  `DscFatoGeradorTipo`, `DscFatoGeradorCausa`, `DscFatoGeradorDetalhe`,
  `NumNivelTensao`, `QtdConsumidoresAfetados`, `QtdConsumidoresAtivos`,
  `DscTipoElementoInterrompido`. Todas as colunas chegam como texto.
- Volume COPEL-DIS: cerca de 650 mil registros por ano.

**Autos de infração**: `NumAutoInfracao`, `DatLavraturaAutoInfracao`,
`NomNaturezaFiscalizacao`, `NomAgenteFiscalizado`, `NumCPFCNPJAgenteFiscalizado`,
`DscTipoPenalidade`, `VlrPenalidade`, `VlrMultaAposJuizo`, `VlrMultaAposDiretoria`,
`DscEnquadramentoAI`, entre outras. Há 3 autos para o CNPJ da COPEL-DIS.

**Problemas de qualidade observados (tratados na limpeza):**

- Linhas duplicadas: metade das linhas de indicadores e parte dos limites são
  cópias exatas.
- `SigAgente` vem com espaços à direita.
- Interrupções com duração zero ou inferior a 3 minutos existem em grande número;
  pelas regras da ANEEL só as de 3 minutos ou mais entram no DEC e no FEC.
- O servidor responde `503` com frequência a leituras parciais dos arquivos grandes;
  o download é feito por arquivo inteiro, com novas tentativas.

### 1.2 INMET — dados históricos das estações automáticas

- Arquivos anuais: `https://portal.inmet.gov.br/uploads/dadoshistoricos/<ano>.zip`
  (cerca de 100 MB por ano, um CSV por estação).
- Catálogo de estações: `https://apitempo.inmet.gov.br/estacoes/T`.
- O servidor recusa conexões sem cabeçalho `User-Agent`; o pipeline envia um
  identificador genérico.
- Licença: o portal não publica um termo de licença explícito junto aos arquivos.
  São dados públicos de órgão federal; o site cita o INMET como fonte. **Ponto a
  confirmar** antes da publicação.
- Formato do CSV: 8 linhas de metadados da estação, depois cabeçalho com `;`,
  vírgula decimal, codificação Latin-1. Colunas usadas: `Data`, `Hora UTC`,
  `PRECIPITAÇÃO TOTAL, HORÁRIO (mm)`, `VENTO, RAJADA MAXIMA (m/s)`,
  `VENTO, VELOCIDADE HORARIA (m/s)`. Horário em UTC.
- **Não há estação automática do INMET dentro de Toledo.** As mais próximas:

| Estação | Código | Distância de Toledo | Situação no catálogo |
|---|---|---|---|
| Marechal Cândido Rondon | A820 | ~35 km | Pane (em 13/12/2026) |
| Goioerê | A825 | ~92 km | Operante |
| Planalto | A855 | ~111 km | Operante |

  A análise usa a A820. Dias sem medição suficiente ficam em uma terceira
  categoria, "sem dado meteorológico", em vez de serem preenchidos com estações
  a mais de 90 km.

### 1.3 IBGE

- Localidades: `https://servicodados.ibge.gov.br/api/v1/localidades/estados/PR/municipios`
- População do Censo 2022: agregado 4709, variável 93
  (`/api/v3/agregados/4709/periodos/2022/variaveis/93?localidades=N6[N3[41]]`).
- Toledo: código `4127700`, 150.470 habitantes (Censo 2022).

### 1.4 Consumidor.gov.br

Opcional no pedido original; fica fora do MVP para manter o escopo e registrada
como item da versão 2.

## 2. Recorte possível para Toledo

- Conjuntos elétricos ativos ligados ao município pela tabela `indqual-municipio`:
  Toledo (15928), Concordia (15968), Marechal Cândido Rondon (14645),
  Assis Chateaubriand (16756) e Pinheiros (16768).
- Nos dados de 2026, que trazem o município de cada interrupção, 86% das
  interrupções registradas em Toledo estão nos conjuntos **Toledo (15928)** e
  **Concordia (15968)**. Esses dois são tratados como conjuntos principais do
  município. Os dois também atendem trechos de municípios vizinhos.
- Consequência: até 2025 só é possível analisar interrupções por conjunto; a
  partir de 2026, também por município. O site declara essa diferença.
- DEC e FEC são publicados por conjunto, nunca por município. A página de Toledo
  mostra os conjuntos principais, um a um, sem somá-los.

## 3. Decisões de metodologia

1. **DEC e FEC anuais** = soma dos valores mensais das siglas `DEC` e `FEC`
   publicadas, comparada ao limite do mesmo ano. Ano em curso aparece como parcial.
2. **Ranking** dos conjuntos da COPEL-DIS pela razão apurado/limite do último ano
   completo, do maior para o menor.
3. **Clima severo**: dia em que a rajada máxima atinge o limiar de vento **ou** a
   chuva acumulada atinge o limiar de chuva. Limiares em arquivo de configuração,
   com valores iniciais de 60 km/h e 50 mm em 24 h. Horários do INMET convertidos
   de UTC para o horário de Brasília antes de agrupar por dia.
4. **Interrupções consideradas**: duração de 3 minutos ou mais, por data de início.
   Tempo de restabelecimento = fim − início; são publicadas mediana e média.
5. **Compensações**: soma anual de `PGUC*` (reais) e `QTUC*` (unidades).
6. **Penalidades**: lista dos autos de infração do CNPJ, com valor e situação.
7. Tudo descritivo. Nenhum texto atribui causa.

## 4. Arquitetura

```
ANEEL / INMET / IBGE
        │  src/cadealuz/download   (arquivos inteiros em data/raw, fora do git)
        ▼
  src/cadealuz/limpeza             (tipos, duplicatas, dois esquemas → um)
        ▼
  src/cadealuz/juncao              (interrupções × clima diário)
        ▼
  src/cadealuz/metricas            (tabelas pequenas)
        ▼
  data/processed/*.json            (versionado; é o que o site lê)
        ▼
  site/ (Astro, HTML estático, gráficos SVG gerados na compilação)
```

- Configuração em `config/`: distribuidora, municípios (código IBGE, conjuntos
  principais, estação meteorológica) e limiares de clima.
- GitHub Actions semanal: baixa, processa, testa, compila o site. A etapa de
  publicação fica desligada até decisão de publicar.

## 5. Plano de implementação

Todas as fases seguem TDD: os testes são escritos e falham antes de o código
existir. Os testes não acessam a rede; usam amostras sintéticas pequenas com as
colunas reais da seção 1. As funções de download recebem a sessão HTTP como
parâmetro, e nos testes as respostas são simuladas.

### Fase 0 — Fundação
- `pyproject.toml`, `.gitignore`, `config/projeto.toml` (distribuidora, período,
  limiares de clima e municípios em um único arquivo) e
  `src/cadealuz/configuracao.py` com `carregar_configuracao(caminho) -> Configuracao`.
- Testes: configuração válida; CNPJ inválido; limiar negativo; município sem
  conjunto principal; endereço de página repetido; arquivo inexistente.

### Fase 1 — Download (`src/cadealuz/download/`)
- `cliente_http.py`: sessão com `User-Agent` genérico e `baixar_arquivo`, que grava
  em arquivo `.parcial`, renomeia ao final, tenta de novo com espera crescente e
  pula arquivos que já estão completos.
- `aneel.py`: lista os recursos de um conjunto pelo CKAN e escolhe pelo nome.
- `inmet.py`: baixa o ZIP anual e extrai só o CSV da estação configurada.
- `ibge.py`: população do Censo 2022.
- Testes: 503, 503, 200 termina em sucesso; 503 em todas as tentativas gera erro
  e não deixa `.parcial`; arquivo já completo não é baixado de novo; recurso
  inexistente gera erro que cita o nome; nome de arquivo malicioso no ZIP é
  rejeitado; estação ausente no ZIP.

### Fase 2 — Limpeza (`src/cadealuz/limpeza/`)
- `numeros.py`, `indicadores.py`, `limites.py`, `interrupcoes.py` (dois esquemas
  → um), `clima.py`, `municipios.py`, `penalidades.py`.
- Testes: duplicatas exatas viram uma linha; `"COPEL-DIS   "` é reconhecido;
  `"12,34"` vira `12.34`; os dois esquemas de interrupções geram a mesma saída;
  colunas desconhecidas geram erro com a lista de colunas; duração de 2 min 59 s
  fica fora e 3 min entra; medição de 02:00 UTC do dia 10 vai para o dia 9 em
  Brasília; rajada em m/s vira km/h; dia com poucas horas medidas é registrado.

### Fase 3 — Junção (`src/cadealuz/juncao/`)
- `classificacao_do_dia.py` e `interrupcoes_com_clima.py`.
- Testes: valor exatamente no limiar conta como severo; chuva sem vento conta;
  dia com poucas horas medidas fica "sem dado", a não ser que as horas medidas já
  alcancem um dos limiares (aí é severo); interrupção
  que cruza a meia-noite conta no dia de início; interrupção fora do período do
  clima fica "sem dado" e não some.

### Fase 4 — Métricas (`src/cadealuz/metricas/`)
- `indicadores_anuais.py`, `ranking.py`, `interrupcoes.py` (quedas por período e
  tempo de restabelecimento), `clima.py`, `compensacoes.py`.
- Testes: 12 meses → ano completo, 9 meses → parcial; ano sem limite → razão
  nula; ano parcial nunca entra no ranking; empate desfeito pelo código do
  conjunto; categoria de clima sem nenhum dia → zeros, sem divisão por zero.

### Fase 5 — Exportação e linha de comando
- `exportacao.py` (JSON com chaves ordenadas, NaN → `null`, saída idêntica quando
  os dados não mudam) e `linha_de_comando.py` (`baixar`, `processar`, `tudo`).
- Teste de integração: o fluxo completo sobre dados sintéticos gera todos os arquivos.

### Fase 6 — Site (`site/`)
- Astro, HTML estático, gráficos SVG gerados na compilação.
- Páginas: início, `municipio/<endereço>`, ranking, clima, metodologia e fontes,
  seus direitos.
- Teste sobre `site/dist`: toda página cita fonte e data de atualização, traz o
  aviso de site independente e não tem link interno quebrado.

### Fase 7 — Automação
- `.github/workflows/atualizacao-semanal.yml`: semanal e manual; lint, testes,
  pipeline e compilação do site. Publicação desligada.

### Arquivos em `data/processed/`
- `metadados.json`: data de geração, limiares em uso, fontes com data do arquivo.
- `ranking_de_conjuntos.json`: ano de referência e lista de conjuntos com DEC,
  FEC, limites, razões e municípios atendidos.
- `municipios/<endereço>.json`: município, população, estação, conjuntos
  principais com série anual, interrupções por ano e por mês, faixas de tempo de
  restabelecimento, causas, resumo por tipo de dia e compensações.
- `distribuidora.json`: compensações anuais e autos de infração.

### Riscos e mitigação
- **Mudança de colunas ou de nomes de recurso na ANEEL**: o esquema é identificado
  pelas colunas e falha com mensagem que lista o que chegou; a execução semanal
  falha de forma visível e os JSON anteriores permanecem.
- **Respostas 503 e downloads interrompidos**: novas tentativas, arquivo `.parcial`.
- **Volume no GitHub Actions** (~2 GB de interrupções): cache dos arquivos de anos
  fechados; só o ano corrente e o anterior são baixados de novo.
- **Estação A820 em pane**: dias ficam "sem dado meteorológico"; o site mostra
  quantos dias estão nessa situação.
- **Fuso das datas da ANEEL**: tratado como horário local; registrado na metodologia.
- **Licença do INMET não confirmada**: pendência para antes da publicação.


## 6. Versão 2 (concluída em 13/12/2026)

O que mudou em relação ao plano acima. Os detalhes e os números estão no
`STATUS.md`.

- **Abrangência.** O estado inteiro (399 municípios) e as cinco distribuidoras
  com concessão no Paraná, no lugar de Toledo e de uma distribuidora. De cada
  distribuidora entram os conjuntos que o arquivo `indqual-municipio.csv` liga
  a algum município paranaense (coluna `SigUF`).
- **Conjuntos de cada município.** Deixaram de ser escritos à mão: saem da
  coluna `CodMunicipioIBGE` dos arquivos de interrupções de 2026 em diante.
- **Clima.** Estações escolhidas pela distância, com troca para a seguinte nos
  dias sem medição; dias sem dado ficam fora das duas categorias; análise de
  sensibilidade com nove combinações de limiares.
- **Desempenho.** Cada arquivo anual de interrupções é lido uma vez.
- **Mapa.** Malha do IBGE (`servicodados.ibge.gov.br/api/v4/malhas/estados/41`,
  em TopoJSON, com `intrarregiao=municipio`), simplificada com o
  `topojson-simplify` e projetada com o `d3-geo` na construção do site.
- **Conjuntos elétricos no mapa.** A ANEEL publica a geometria na BDGD: um
  arquivo File Geodatabase por distribuidora e por ano no portal ArcGIS
  (`https://www.arcgis.com/sharing/rest/content/items/<identificador>/data`),
  com a camada `CONJ` (campos `COD_ID` e `NOME`, SIRGAS 2000). O serviço
  `SRD/Conjuntos` do SIGEL está desatualizado (2020) e não foi usado.
- **Novos arquivos em `data/processed/`:** `mapa.json`, `clima_do_estado.json`,
  `distribuidoras.json` (no lugar de `distribuidora.json`),
  `malha_dos_municipios.topojson` e `malha_dos_conjuntos.geojson`.
