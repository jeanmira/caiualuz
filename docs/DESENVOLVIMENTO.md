# Guia de desenvolvimento

Como rodar o pipeline e o site na sua máquina. As fontes, a metodologia e as
limitações estão no [README](../README.md). O pacote Python e as pastas ainda
usam o nome `cadealuz` (veja [Como renomear](#como-renomear)).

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
npm run test:site  # mapa, história e temas no site construído e no navegador
npm run cores      # relatório de contraste e daltonismo (docs/acessibilidade-das-cores.md)
```

### Regravar a demonstração

O GIF do README e os vídeos de `docs/capturas` saem de um roteiro automatizado
(`site/scripts/gravar-demonstracao/`), que serve a pasta `dist` sozinho e grava
em tela de computador (1440 x 900) e de celular (390 x 844). Precisa do ffmpeg
com libx264; se ele não estiver no sistema, informe o caminho em `FFMPEG`:

```bash
cd site
npm run build && FFMPEG=/caminho/do/ffmpeg npm run demonstracao
```

Uma forma de obter um ffmpeg com libx264 sem instalar nada no sistema:
`python3 -m venv /tmp/ffmpeg && /tmp/ffmpeg/bin/pip install imageio-ffmpeg`,
e o caminho sai de
`/tmp/ffmpeg/bin/python -c "import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())"`.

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
site/                   site estático (Astro); JavaScript só na inicial, municípios e ranking
site/src/mapa/          regras do mapa, desenho da malha e interação (D3)
site/src/historia/      história da página inicial: montagem e coreografia (GSAP)
site/src/movimento/     movimento leve das páginas de município e ranking
site/src/cores/         contas de contraste e de daltonismo
docs/adr/               registros de decisão de arquitetura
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
`site/src/configuracao_do_site.ts`, `name` em `site/package.json`, o README e este guia.

## Licença

Código sob a PolyForm Noncommercial License 1.0.0 (veja
[LICENSE.md](../LICENSE.md)). Os dados pertencem aos órgãos que os publicam; os
da ANEEL estão sob a ODbL.
