# cadealuz

Site estático que mostra, só com dados públicos oficiais, com que frequência e
por quanto tempo falta energia elétrica em cada município do Paraná. A página
inicial é um mapa do estado; cada um dos 399 municípios tem a sua página. Entram
as cinco distribuidoras com concessão no estado: Copel Distribuição, Cocel,
Energisa Sul-Sudeste, CPFL Santa Cruz e Pacto Energia PR.

O nome `cadealuz` é provisório (veja [Como renomear](#como-renomear)).

> **Aviso.** Projeto independente e não oficial. Não tem vínculo com as
> distribuidoras, com a ANEEL nem com qualquer órgão público. Os números são
> calculados a partir de dados abertos e podem conter erros; em caso de dúvida,
> vale a fonte original.

## O que o site mostra

0. Mapa do Paraná por município (interrupções por mil unidades consumidoras,
   tempo para a luz voltar e percentual de quedas em tempo bom), com linha do
   tempo, busca e uma segunda camada por conjunto elétrico (DEC e FEC como
   percentual do limite).
1. DEC e FEC dos conjuntos elétricos que atendem cada município, ano a ano,
   comparados com os limites da ANEEL.
2. Ranking dos conjuntos que atendem o estado, do maior para o menor DEC em
   relação ao limite.
3. Interrupções que começaram em dias de clima severo e em dias de tempo bom.
4. Número de interrupções por período e tempo de restabelecimento.
5. Compensações pagas aos consumidores e autos de infração.

As análises são descritivas. O site não afirma o que causou as interrupções.

## Fontes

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

## Como reproduzir

Requisitos: Python 3.12 ou mais novo e Node.js 22 (a versão exata está em
`.nvmrc`; com o nvm, `nvm install` dentro da pasta do projeto).

```bash
# 1. Pipeline de dados
python -m venv .venv
.venv/bin/pip install --require-hashes -r requirements-dev.lock
.venv/bin/pip install --no-deps -e .
.venv/bin/python -m cadealuz baixar      # baixa os arquivos para data/raw (alguns GB)
.venv/bin/python -m cadealuz processar   # grava os JSON em data/processed (cerca de 3 minutos)
.venv/bin/python -m cadealuz conjuntos   # opcional: contorno dos conjuntos (baixa 2 GB; muda uma vez por ano)

# 2. Testes e estilo
.venv/bin/pytest
.venv/bin/ruff check .

# 3. Site
cd site
npm ci
npm run dev        # http://localhost:4321
npm test           # regras do mapa
npm run build      # gera site/dist
npm run verificar  # confere o site construído
npx playwright install chromium   # só na primeira vez
npm run test:site  # mapa no site construído e no navegador
```

As versões das dependências Python ficam travadas em `requirements.lock` e
`requirements-dev.lock`. Para atualizá-las: `pip-compile --generate-hashes`
(os comandos completos estão no começo de cada arquivo).

`data/raw` fica fora do git por causa do tamanho. `data/processed` é versionado:
são arquivos JSON (cerca de 14 MB), e o site é construído só a partir deles.

## Estrutura

```
config/projeto.toml     distribuidoras, estado, estações e limiares de clima
src/cadealuz/           pipeline: download, limpeza, junção, métricas, exportação
tests/                  testes do pipeline (pytest)
data/raw/               arquivos baixados (fora do git)
data/processed/         JSON lidos pelo site
site/                   site estático (Astro); só a página inicial leva JavaScript
site/src/mapa/          regras do mapa, desenho da malha e interação (D3)
site/tests/             testes do mapa (node --test e Playwright)
.github/workflows/      atualização semanal e publicação (desligada)
```

## Atualização e publicação

- `.github/workflows/atualizar-dados.yml` roda toda segunda-feira: testa, baixa,
  processa, constrói o site e registra `data/processed` no repositório. Não
  publica nada.
- `.github/workflows/publicar-site.yml` publica no GitHub Pages. Está desligado:
  só roda manualmente e exige a variável `PUBLICACAO_HABILITADA` com o valor
  `true`.
- Para o Cloudflare Pages: diretório raiz `site`, comando `npm run build`,
  saída `dist`. O arquivo `site/public/_headers` já define os cabeçalhos de
  segurança.
- O endereço público é informado pelas variáveis de ambiente `ENDERECO_DO_SITE`
  e `CAMINHO_BASE` na hora da construção.

## Como mudar a abrangência

- **Outro estado ou outra distribuidora:** troque a sigla e o código do estado
  em `[abrangencia]` e a lista `[[distribuidoras]]` em `config/projeto.toml`, e
  rode o pipeline de novo. As páginas dos municípios são criadas
  automaticamente.
- **Estações de um município:** por padrão valem as mais próximas. Para fixar à
  mão, use `[estacoes_meteorologicas.definidas_por_municipio]`.
- **Contorno dos conjuntos:** a ANEEL publica uma base nova por ano. Atualize os
  identificadores em `[[bases_geograficas]]` e rode `python -m cadealuz conjuntos`.

## Como renomear

O nome aparece em poucos lugares: `name` em `pyproject.toml`, a pasta
`src/cadealuz` (e os `import`), `NOME_DO_SITE` em
`site/src/configuracao_do_site.ts`, `name` em `site/package.json` e este README.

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

## Licença

Código sob a licença MIT (veja [LICENSE](LICENSE)). Os dados pertencem aos órgãos
que os publicam; os da ANEEL estão sob a ODbL.
