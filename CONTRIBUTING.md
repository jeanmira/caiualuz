# Como contribuir

Correções de dados, de código e de texto são bem-vindas. Este guia diz como
propor uma mudança e o que é conferido antes de ela entrar.

## Antes de começar

- **Mudança pequena** (erro de digitação, teste, correção pontual): abra a PR
  direto.
- **Mudança grande** (recurso novo, regra de cálculo, visual): abra uma
  [issue](https://github.com/jeanmira/caiualuz/issues/new/choose) primeiro. Assim
  ninguém trabalha em algo que não vai entrar.
- **Número errado no site:** use o modelo "Erro nos dados" e informe a fonte
  oficial. Sem ela não há como conferir.
- **Vulnerabilidade:** siga o [SECURITY.md](SECURITY.md), sem issue pública.

Quem participa segue o [código de conduta](CODE_OF_CONDUCT.md).

## Fluxo de branches

```mermaid
flowchart LR
    F["feature/nome"] -->|PR| D[develop]
    D -->|PR de versão| M[main]
    P[Dependabot] -->|PR| D
    S["dados/atualizacao-..."] -->|PR| D
```

- `main` é o que está publicado no repositório. Só recebe PR do `develop`.
- `develop` junta o trabalho da próxima versão.
- Trabalho novo sai do `develop`, num branch `feature/nome-curto`.

```bash
git switch develop && git pull
git switch -c feature/nome-curto
# ... mudanças e commits ...
git push -u origin feature/nome-curto   # depois, abra a PR para develop
```

Quem não tem acesso de escrita faz o mesmo a partir de um fork.

## Como rodar

O site precisa só do Node.js 22:

```bash
cd site
npm ci
npm run build && npm run preview   # http://localhost:4321
```

O pipeline precisa do Python 3.12 e, para refazer os dados, de alguns GB de
arquivos públicos. Os comandos estão no
[guia de desenvolvimento](docs/DESENVOLVIMENTO.md).

## Testes e verificação dos dados

```bash
# Na raiz, com o ambiente Python ativo
ruff check . && ruff format --check .
pytest --cov=src                     # cobertura mínima de 90%
bandit -q -r src

# Em site/
npm run tipos && npm run estrutura && npm test
npm run build && npm run verificar && npm run links && npm run ortografia
npm run test:site && npm run test:visual
```

Os números são calculados por duas implementações sem código em comum: o pipeline
(`src/caiualuz`) e a verificação (`verificacao`). **Quem muda uma regra de cálculo
muda as duas** e, com os arquivos brutos baixados, roda:

```bash
python -m caiualuz processar   # refaz data/processed
python -m verificacao          # refaz docs/verificacao e compara
```

Quem muda um esquema ou um JSON do site roda também
`python -m scripts.dicionario_de_dados`, que refaz o
[dicionário](docs/dados/dicionario.md) e os diagramas.

A verificação precisa terminar com 0 divergências, e os dois resultados entram na
mesma PR. Quem muda um arquivo de `data/referencia` atualiza o `FONTE.md` da
pasta.

## O que o robô confere na PR

O workflow "Verificação da contribuição" roda tudo o que está acima e mais
quatro regras. Ele comenta o resultado na PR, com o que fazer em cada falha.

| Regra | Por quê |
|---|---|
| A PR vai para `develop`, e só o `develop` vai para `main` | Toda mudança passa pela mesma conferência |
| Nenhum arquivo novo ou alterado passa de 5 MB | O arquivo pesa em todo clone, para sempre |
| Dado alterado vem com a fonte ou o recálculo | Todo número precisa ter origem conhecida |
| Textos do site e do README em linguagem neutra | Veja abaixo |

A lista completa está em
[`.github/verificacoes.toml`](.github/verificacoes.toml). Na integração contínua,
que não tem os arquivos brutos, o recálculo roda sobre uma amostra e compara
`data/processed` com o último recálculo enviado.

## Linguagem dos textos

O site descreve o que os arquivos públicos registram.

- **Descritiva e neutra:** sem adjetivo sobre empresas, órgãos ou pessoas.
- **Sem culpa e sem causa:** os arquivos trazem a categoria informada pela
  distribuidora, e o site a apresenta assim.
- **Sem política:** nada sobre governos, partidos ou eleições.
- **Marcas só para identificar:** o nome da distribuidora aparece como nome, nunca
  como elogio ou crítica, e sem logotipo.
- **Fonte e data em cada número**, com o período a que ele se refere.

Os termos que o robô acusa, com o motivo de cada grupo, estão em
[`.github/linguagem.toml`](.github/linguagem.toml).

| Em vez de | Escreva |
|---|---|
| "a cidade sofre com as quedas" | "o município teve 94 interrupções por mil unidades consumidoras em 2025" |
| "a distribuidora estourou o limite" | "o DEC apurado ficou acima do limite da ANEEL em 2025" |

## Commits

Em português, no formato `tipo: descrição curta`, um assunto por commit:

- `feat`: recurso novo
- `fix`: correção
- `docs`: documentação
- `test`: testes
- `refactor`: mudança interna, sem efeito no resultado
- `perf`: desempenho
- `data`: dados reprocessados
- `ci`, `build`, `chore`: automação, dependências e organização

O corpo do commit explica o motivo, quando ele não é óbvio.

## Licença e CLA

O código usa a [PolyForm Noncommercial 1.0.0](LICENSE.md), que permite o uso não
comercial. O autor também oferece licença comercial à parte. Para que isso
continue possível com código de outras pessoas, **toda contribuição exige aceitar
o [CLA](CLA.md)** (acordo de licença de contribuição).

Em resumo: você continua dono do que escreveu e permite que o autor do projeto
use e licencie a contribuição, inclusive comercialmente. A aceitação é pedida uma
vez, na primeira PR.

Os dados derivados da ANEEL seguem a [ODbL 1.0](LICENSE-DATA.md), e o CLA não muda
isso.
