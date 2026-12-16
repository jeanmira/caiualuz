# Guia de desenvolvimento

Como rodar o pipeline e o site na sua máquina. As fontes, a metodologia e as
limitações estão no [README](../README.md).

## Como reproduzir

Requisitos: Python 3.12 ou mais novo e Node.js 22 (a versão exata está em
`.nvmrc`; com o nvm, `nvm install` dentro da pasta do projeto).

```bash
git clone https://github.com/jeanmira/caiualuz.git
cd caiualuz

# 1. Pipeline de dados
python -m venv .venv
.venv/bin/pip install --require-hashes -r requirements-dev.lock
.venv/bin/pip install --no-deps -e .
.venv/bin/python -m caiualuz baixar      # baixa ANEEL e INMET para data/raw (alguns GB)
.venv/bin/python -m caiualuz processar   # grava os JSON em data/processed (cerca de 3 minutos)
.venv/bin/python -m verificacao          # refaz os números com a segunda implementação (docs/verificacao)
.venv/bin/python -m caiualuz conjuntos   # opcional: contorno dos conjuntos (baixa 2 GB; muda uma vez por ano)

.venv/bin/python -m caiualuz atualizar-ibge  # opcional: renova a cópia do IBGE, que já está no repositório

# 2. Testes, estilo e segurança
# Os testes comparam data/processed com o recálculo de docs/verificacao: depois de
# processar dados novos, rode "python -m verificacao" antes deles.
.venv/bin/pytest --cov=src     # falha abaixo de 90% de cobertura
.venv/bin/ruff check . && .venv/bin/ruff format --check .
.venv/bin/bandit -q -r src
.venv/bin/pip-audit --strict --require-hashes --disable-pip -r requirements.lock -r requirements-dev.lock

# 3. Site
cd site
npm ci
npm run dev        # http://localhost:4321
npm run tipos      # verificação de tipos (astro check)
npm run estrutura  # complexidade e tamanho das funções (ESLint) e duplicação (jscpd)
npm test           # regras do mapa
npm run build      # gera site/dist
npm run verificar  # confere o site construído
npm run links      # links internos e âncoras do site construído
npm run links:externos  # também os externos (rede; cache de 7 dias em site/.cache)
npm run ortografia # português do texto das páginas, do README e de docs/
npx playwright install chromium   # só na primeira vez
npm run test:site  # mapa, história e temas no site construído e no navegador (Chromium)
npm run test:firefox  # os testes de navegador em Firefox (npx playwright install firefox)
npm run test:janela   # os mesmos testes em Chromium com a janela visível
npm run test:visual   # regressão: fluxos e capturas de referência (celular e computador)
npm run test:acessibilidade  # axe-core (WCAG 2.2 A e AA) nas páginas principais
ATUALIZAR_CAPTURAS=1 npm run test:visual   # grava capturas novas depois de uma mudança visual
                                            # proposital ou de um reprocessamento que mude números
npm run cores      # relatório de contraste e daltonismo (docs/acessibilidade-das-cores.md)
```

### Regravar a demonstração

O GIF do README e os vídeos de `docs/capturas` saem de um roteiro automatizado
(`site/scripts/gravar-demonstracao/`), que serve a pasta `dist` sozinho e grava
em tela de computador (1440 x 900) e de celular (390 x 844), com um cursor
desenhado que segue o mouse e círculos nos toques do celular. Precisa do ffmpeg
com `libx264`; se ele não estiver no sistema, informe o caminho em `FFMPEG`:

```bash
cd site
npm run build && FFMPEG=/caminho/do/ffmpeg npm run demonstracao
```

Para regravar só uma parte, passe os nomes depois de `--`:
`npm run demonstracao -- gif celular` (as partes são `completa`, `gif` e
`celular`).

Uma forma de obter um ffmpeg com `libx264` sem instalar nada no sistema:
`python3 -m venv /tmp/ffmpeg && /tmp/ffmpeg/bin/pip install imageio-ffmpeg`,
e o caminho sai de
`/tmp/ffmpeg/bin/python -c "import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())"`.

As versões das dependências Python ficam travadas em `requirements.lock` e
`requirements-dev.lock`. Para atualizá-las: `pip-compile --generate-hashes`
(os comandos completos estão no começo de cada arquivo).

Cada tabela do pipeline tem um esquema Pandera (`src/caiualuz/esquemas.py`,
documentado em [`verificacao/esquemas.md`](verificacao/esquemas.md)). Uma
violação para o `processar` com a lista das regras violadas; uma regra nova
precisa ser conferida antes nos arquivos reais, para não reprovar dado válido.

`data/raw` fica fora do git por causa do tamanho. `data/processed` é versionado:
são arquivos JSON (cerca de 14 MB), e o site é construído só a partir deles.

## Estrutura

```
config/projeto.toml     distribuidoras, estado, estações e limiares de clima
src/caiualuz/           pipeline: download, limpeza, junção, métricas, exportação
tests/                  testes do pipeline (pytest)
data/raw/               arquivos baixados (fora do git)
data/referencia/ibge/   cópia da malha e da população do IBGE, com FONTE.md
data/processed/         JSON lidos pelo site
site/                   site estático (Astro); JavaScript só na inicial, municípios e ranking
site/src/mapa/          regras do mapa, desenho da malha e interação (D3)
site/src/historia/      história da página inicial: montagem e coreografia (GSAP)
site/src/movimento/     movimento leve das páginas de município e ranking
site/src/cores/         contas de contraste e de daltonismo
docs/adr/               registros de decisão de arquitetura
docs/dados/             modelo, dicionário e fluxo dos dados; gerados em parte por
                        python -m scripts.dicionario_de_dados
site/tests/             testes do mapa (node --test e Playwright)
.github/workflows/      integração contínua e atualização semanal dos dados
```

## Integração contínua e atualização dos dados

- `.github/workflows/verificacao-da-contribuicao.yml` roda em cada pull request
  para develop e main, com todas as verificações de
  `.github/verificacoes.toml`, e comenta o resultado. Nas PRs de forks, o
  comentário e os rótulos ficam com `contribuicao-externa.yml`, que não executa
  código da PR.
- `.github/workflows/integracao-continua.yml` roda a cada push em main e em
  develop e toda madrugada (03:23 em Brasília): pytest com cobertura
  mínima de 90%, ruff, bandit, pip-audit, npm audit, verificação de tipos,
  testes de regras do site, construção, verificação, links internos,
  ortografia, testes no navegador e regressão visual; na execução da madrugada,
  também os links externos.
  As ações são fixadas pelo hash do commit; `tests/test_integracao_continua.py`
  confere isso.
- `.github/workflows/seguranca.yml` roda o CodeQL (Python e JavaScript/TypeScript)
  e o gitleaks sobre todo o histórico, a cada push em main e em develop, em pull
  requests e aos domingos.
- `.github/workflows/scorecard.yml` publica a nota do OpenSSF Scorecard a cada push
  em main e toda semana. O item "Fuzzing" é atendido pelos testes de propriedade de
  `site/tests/propriedades.test.ts`.
- O pipeline só baixa dos domínios das quatro fontes
  (`DOMINIOS_PERMITIDOS` em `src/caiualuz/download/cliente_http.py`), conferidos
  também depois de cada redirecionamento. Uma fonte nova precisa entrar nessa lista.
- `.github/dependabot.yml` abre pull requests semanais para pip, npm e as ações.
  Os locks do Python (`requirements.lock` e `requirements-dev.lock`, com hashes)
  não são atualizados por ele; para regenerá-los:
  `.venv/bin/pip-compile --allow-unsafe --extra=desenvolvimento --generate-hashes --output-file=requirements-dev.lock --strip-extras pyproject.toml`
  (e o mesmo sem `--extra` para `requirements.lock`).
- `.github/workflows/atualizar-dados.yml` roda toda segunda-feira: testa, baixa
  os arquivos novos das fontes, processa e envia o resultado num branch
  `dados/atualizacao-...`, com o link para abrir a PR para develop. Se uma fonte estiver fora do ar, espera 10 minutos e tenta de
  novo, até três vezes (`scripts/baixar_com_novas_tentativas.sh`); se ela não
  voltar, a execução termina com um aviso e os dados publicados não mudam. O
  mesmo vale quando os dados novos mudam um número citado à mão no README. Um
  push que muda o pipeline ou o workflow roda o mesmo caminho, sem registrar.

## Como mudar a abrangência

- **Outro estado ou outra distribuidora:** troque a sigla e o código do estado
  em `[abrangencia]` e a lista `[[distribuidoras]]` em `config/projeto.toml`, e
  rode o pipeline de novo. As páginas dos municípios são criadas
  automaticamente. O que mais precisa mudar está em
  [Como adaptar para outro estado](dados/fluxo.md#como-adaptar-para-outro-estado).
- **Estações de um município:** por padrão valem as mais próximas. Para fixar à
  mão, use `[estacoes_meteorologicas.definidas_por_municipio]`.
- **Contorno dos conjuntos:** a ANEEL publica uma base nova por ano. Atualize os
  identificadores em `[[bases_geograficas]]` e rode `python -m caiualuz conjuntos`.

## Como renomear

O nome aparece em poucos lugares: `name` em `pyproject.toml`, a pasta
`src/caiualuz` (e os `import`), `NOME_DO_SITE` em
`site/src/configuracao_do_site.ts`, `name` em `site/package.json`, o README e este guia.

## Licença

Código sob a PolyForm Noncommercial License 1.0.0 (veja
[LICENSE.md](../LICENSE.md)). Os dados pertencem aos órgãos que os publicam; os
da ANEEL estão sob a ODbL.
