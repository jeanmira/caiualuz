# cadealuz

Site estático que mostra, só com dados públicos oficiais, com que frequência e
por quanto tempo falta energia elétrica nas regiões atendidas pela Copel
Distribuição, no Paraná. A primeira versão cobre Toledo (PR) e traz o ranking de
todos os conjuntos elétricos da distribuidora.

O nome `cadealuz` é provisório (veja [Como renomear](#como-renomear)).

> **Aviso.** Projeto independente e não oficial. Não tem vínculo com a
> distribuidora, com a ANEEL nem com qualquer órgão público. Os números são
> calculados a partir de dados abertos e podem conter erros; em caso de dúvida,
> vale a fonte original.

## O que o site mostra

1. DEC e FEC dos conjuntos elétricos que atendem cada município, ano a ano,
   comparados com os limites da ANEEL.
2. Ranking dos conjuntos da distribuidora, do maior para o menor DEC em relação
   ao limite.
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

Os dados da ANEEL são publicados sob a licença Open Database License (ODbL). O
projeto não usa mapas de falta de energia em tempo real nem faz coleta contínua:
só baixa os arquivos consolidados, uma vez por semana.

Os nomes dos arquivos e das colunas usados estão em [PLAN.md](PLAN.md).

## Metodologia

- **Conjuntos e municípios.** A ANEEL apura a continuidade por conjunto
  elétrico, e não por município. Cada município usa os conjuntos que concentram
  a maior parte das suas interrupções (`config/projeto.toml`). Os números são do
  conjunto inteiro, incluindo a parte em municípios vizinhos.
- **DEC e FEC anuais.** Soma dos valores mensais publicados. Ano com menos de 12
  meses é marcado como incompleto e fica fora do ranking.
- **Ranking.** DEC apurado dividido pelo limite do mesmo ano, no último ano
  completo.
- **Interrupções.** Contam as de 3 minutos ou mais, no dia em que começaram,
  incluindo as programadas e as que a regulação exclui do DEC e do FEC. O tempo
  de restabelecimento é a mediana da duração das não programadas.
- **Clima.** Estação automática do INMET mais próxima do município, com as horas
  convertidas de UTC para o horário de Brasília. Dia de clima severo: rajada de
  60 km/h ou mais, ou chuva de 50 mm ou mais. Dia com menos de 18 horas medidas
  e sem registro severo fica "sem dado meteorológico". Os limiares são escolhas
  do projeto e ficam em `config/projeto.toml`.
- **Compensações.** Soma de todos os tipos publicados (mês, trimestre, ano, dia
  crítico e situação de emergência), conforme a lista de siglas da ANEEL.

A página "Metodologia e fontes" do site traz a mesma explicação para o leitor.

## Como reproduzir

Requisitos: Python 3.12 ou mais novo e Node.js 20.

```bash
# 1. Pipeline de dados
python -m venv .venv
.venv/bin/pip install -e ".[desenvolvimento]"
.venv/bin/python -m cadealuz baixar      # baixa os arquivos para data/raw (alguns GB)
.venv/bin/python -m cadealuz processar   # grava os JSON em data/processed

# 2. Testes e estilo
.venv/bin/pytest
.venv/bin/ruff check .

# 3. Site
cd site
npm ci
npm run dev        # http://localhost:4321
npm run build      # gera site/dist
npm run verificar  # confere o site construído
```

`data/raw` fica fora do git por causa do tamanho. `data/processed` é versionado:
são poucos arquivos JSON pequenos, e o site é construído só a partir deles.

## Estrutura

```
config/projeto.toml     distribuidora, municípios, estações e limiares de clima
src/cadealuz/           pipeline: download, limpeza, junção, métricas, exportação
tests/                  testes do pipeline (pytest)
data/raw/               arquivos baixados (fora do git)
data/processed/         JSON lidos pelo site
site/                   site estático (Astro, sem JavaScript no navegador)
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

## Como incluir um município

Acrescente um bloco `[[municipios]]` em `config/projeto.toml` com o código do
IBGE, os conjuntos elétricos principais e a estação do INMET mais próxima, e
rode o pipeline de novo. A página do município é criada automaticamente.

## Como renomear

O nome aparece em poucos lugares: `name` em `pyproject.toml`, a pasta
`src/cadealuz` (e os `import`), `NOME_DO_SITE` em
`site/src/configuracao_do_site.ts`, `name` em `site/package.json` e este README.

## Limitações

- Indicadores são médias por conjunto; uma rua ou um bairro pode ter situação
  bem diferente.
- A estação meteorológica de Toledo fica a cerca de 35 km, em Marechal Cândido
  Rondon, e teve períodos sem medição (por exemplo, cerca de metade de 2024).
- Os limiares de clima severo não são uma definição oficial.
- Os arquivos de interrupções anteriores a 2026 não informam o município; por
  isso a análise é feita por conjunto.
- Os dados do ano corrente são parciais e podem ser revisados.
- Alguns registros de interrupção têm duração de semanas ou meses e são
  mantidos como publicados.
- A licença de uso dos dados históricos do INMET não está explícita no portal e
  precisa ser confirmada antes da publicação.

## Licença

Código sob a licença MIT (veja [LICENSE](LICENSE)). Os dados pertencem aos órgãos
que os publicam; os da ANEEL estão sob a ODbL.
