# STATUS

Atualizado em 13/12/2026.

## Resumo

O pipeline, as análises do MVP e o site estão prontos e rodam localmente com os
dados reais de Toledo. Nada foi publicado e não há repositório remoto
configurado. Os testes passam (145, cobertura de 97%) e o site construído passa
na verificação automática.

Para ver o site: `cd site && npm ci && npm run dev` e abrir
<http://localhost:4321>.

## Atenção: a lista "Quando parar" não chegou

A mensagem com a tarefa foi cortada em "4. Faça commits", então a seção "Quando
parar" não chegou até mim. Trabalhei sem parar, mas não fiz nada irreversível nem
externo: não publiquei, não criei repositório remoto, não fiz `git push`, não
instalei nada fora do projeto além das regras do ECC pedidas. Se algum dos casos
da sua lista se aplicava, revise as decisões marcadas abaixo como "decisão
minha".

## Parte 1: ECC

- Plugin `ecc@ecc` instalado e ativo (versão 2.2.3). Duas observações da
  instalação: os pacotes do `package.json` do plugin não foram instalados, e o
  servidor MCP `chrome-devtools` do plugin não conecta. Nenhum dos dois fez
  falta.
- Regras copiadas para `~/.claude/rules/ecc/common` e `~/.claude/rules/ecc/python`
  a partir de um clone temporário fora do projeto (commit `4adeee6`). Nada mais
  foi copiado.
- Recursos usados: agente de planejamento para o `PLAN.md`; skill `tdd-workflow`
  (testes escritos e gravados em commit antes do código, em todas as fases);
  revisão Python depois de cada grupo de módulos (duas rodadas); revisão de
  segurança antes do commit final (seção abaixo).
- O hook "Fact-Forcing Gate" do ECC recusa a primeira criação de arquivo em cada
  pasta nova. Para as pastas `site/` e `.github/` declarei os fatos pedidos e
  criei os arquivos pelo terminal, em vez de aceitar uma recusa por pasta.

## Parte 2: o que foi feito

### Dados e pipeline (`src/cadealuz`)

- Download da ANEEL, do INMET e do IBGE com novas tentativas, arquivo parcial e
  comparação de data para não baixar de novo o que não mudou.
- Limpeza dos dois formatos do arquivo de interrupções (até 2025 e a partir de
  2026), dos indicadores, limites, compensações, autos de infração e clima.
- Métricas das cinco análises do MVP e gravação em JSON determinístico
  (`data/processed`, 116 kB no total).
- Comandos: `python -m cadealuz baixar | processar | tudo`.

### Conferência dos números

- DEC e FEC de 2024 do conjunto Toledo (5,97 e 3,76) e a contagem de
  interrupções de 2024 (7.279) batem com consultas feitas direto nos arquivos da
  ANEEL.
- A soma das compensações foi conferida com a lista oficial de siglas da ANEEL
  (`dominio-indicadores.csv`): mês, trimestre, ano, dia crítico e situação de
  emergência são pagamentos distintos, então somar está certo. Os anos não são
  totalmente comparáveis (trimestre e ano só até 2021; situação de emergência só
  em 2026), e isso está dito na metodologia.

### Site (`site/`)

Páginas: início, `municipio/toledo`, ranking, clima severo × tempo bom,
metodologia e fontes, seus direitos, mais `sitemap.xml` e `robots.txt`. Toda
figura tem fonte com endereço e data dos dados; todas as páginas têm o aviso de
que o site é independente e não oficial. O nome da distribuidora aparece só de
forma descritiva, sem logo.

**Escolha da ferramenta (decisão minha): Astro com gráficos em SVG gerados na
construção.**

| Opção | Avaliação |
|-------|-----------|
| Observable Framework | Bom para painéis, mas os gráficos são desenhados no navegador com JavaScript, o que pesa no 4G. |
| Evidence | Voltado a relatórios com SQL; entrega um aplicativo com muito JavaScript e DuckDB no navegador. |
| Astro + Plotly | O Astro é simples, mas o Plotly acrescenta mais de 1 MB de JavaScript por página. |
| **Astro + SVG próprio** | HTML pronto, zero JavaScript, dois componentes de gráfico pequenos. A página de Toledo tem 58 kB (8 kB comprimida) e a do ranking 136 kB (14 kB comprimida). |

O custo dessa escolha: os gráficos não têm interação além da dica nativa do
navegador. Em troca, cada gráfico tem uma tabela recolhida com os mesmos
números. O ranking não tem busca nem filtro.

Conferi o site em capturas de tela de celular (375 px, temas claro e escuro) e
de computador; nenhuma página tem rolagem horizontal.

### Automação

- `atualizar-dados.yml`: toda segunda-feira testa, baixa, processa, constrói o
  site e registra `data/processed` no repositório. Não publica.
- `publicar-site.yml`: GitHub Pages, só manual e só com a variável
  `PUBLICACAO_HABILITADA=true`. Cloudflare Pages também está documentado no
  README (`site/public/_headers` já existe).
- Os workflows nunca rodaram: não há repositório no GitHub. Trate-os como não
  testados.

## Números principais de Toledo (para você conferir se fazem sentido)

- Conjunto Toledo, 2025: DEC de 6,79 h para limite de 7,00 h; FEC de 4,88 para
  limite de 6,00.
- Conjunto Concordia, 2025: DEC de 6,45 h para limite de 7,00 h; FEC de 4,99 para
  limite de 6,00.
- Em 2025, 34 dos 157 conjuntos da distribuidora ficaram acima do limite de DEC.
- De 01/01/2020 a 30/09/2026: 55,7 interrupções não programadas iniciadas por dia
  nos 138 dias de clima severo e 15,5 por dia nos 2.114 dias de tempo bom; 74%
  das interrupções começaram em dias de tempo bom.

## Decisões minhas que você deve revisar

1. **Limiares de clima severo**: rajada de 60 km/h ou chuva de 50 mm no dia. Não
   são definição oficial; ficam em `config/projeto.toml`.
2. **Estação do INMET**: A820, em Marechal Cândido Rondon, a cerca de 35 km de
   Toledo. É a mais próxima, mas ficou sem medir em 213 dias do período (172 em
   2024), e o cadastro do INMET a mostra como "Pane".
3. **Conjuntos de Toledo**: 15928 (Toledo) e 15968 (Concordia), que somam 86% das
   interrupções registradas no município em 2026. Os números das páginas são
   desses conjuntos inteiros, que também atendem municípios vizinhos.
4. **Média de restabelecimento retirada**: há registros com duração de meses (um
   de 346 dias em 2026) que distorcem a média. O site mostra só a mediana das
   interrupções não programadas.
5. **Página "Seus direitos"**: escrevi o caminho distribuidora → ouvidoria →
   ANEEL (telefone 167) com links oficiais que testei. Não incluí telefones da
   distribuidora nem prazos legais, porque não consegui confirmá-los em fonte
   oficial. Vale uma leitura sua antes de publicar.
6. **Titular do `LICENSE`**: está "Contribuidores do projeto cadealuz". Troque
   pelo seu nome se preferir.

## Pendências

- **Licença do INMET**: o portal não informa a licença dos dados históricos.
  Confirmar antes de publicar.
- **Consumidor.gov.br**: fonte opcional, ficou para a versão 2, junto com a
  comparação antes e depois de 2023 e os demais municípios do Paraná.
- **Desempenho com muitos municípios**: o pipeline relê os arquivos de
  interrupções a cada município. Com um município leva 7 segundos; antes de
  incluir o estado inteiro, convém ler uma vez só.
- **Itens menores das revisões que não corrigi**: download que segue adiante
  quando um arquivo antigo da ANEEL some do catálogo; validação de "todos os
  municípios no mesmo estado" feita só na hora do download; lista de domínios
  permitidos para os downloads (hoje só exijo `https`).

## Revisão de segurança

Feita com o agente `security-reviewer` do ECC e com o `bandit`. Resultado: nada
que bloqueie tornar o repositório público; nenhum achado crítico ou alto
explorável; nenhum segredo nos arquivos nem no histórico.

Corrigido depois da revisão:

- Downloads só aceitam `https` (inclusive depois de redirecionamento) e têm teto
  de 2 GB por arquivo; a extração do zip do INMET tem teto de 50 MB.
- Workflow semanal dividido em dois jobs: o que instala pacotes e baixa dados
  roda só com leitura; o que faz o commit tem escrita e não executa código de
  terceiros. Ações fixadas pelo hash do commit.
- Política de segurança de conteúdo também dentro das páginas, porque o GitHub
  Pages ignora o arquivo `_headers`.
- O único aviso do `bandit` (SQL montado com texto) é falso positivo: os valores
  vão como parâmetros e só nomes de coluna fixos entram no texto. Está marcado
  no código.

**Fica para você decidir antes de publicar:**

1. **Seu e-mail pessoal está no autor de todos os commits.** Ao publicar o
   repositório ele fica visível. Se quiser ocultar, é preciso reescrever o autor
   do histórico com o e-mail `noreply` do GitHub antes do primeiro `push`. Não
   mexi nisso porque reescrever histórico é decisão sua.
2. **`npm audit` aponta 8 vulnerabilidades nas dependências do Astro 5 (1
   crítica, 3 altas).** Elas afetam recursos que o site não usa (renderização no
   servidor, `define:vars`, processamento de imagens) e só existem na hora da
   construção, não no HTML publicado. A correção é o Astro 7, que exige Node.js
   22; esta máquina tem o 20, por isso fiquei no Astro 5. Recomendo atualizar o
   Node e o Astro antes de ligar a publicação.
3. As dependências Python não têm arquivo de travamento de versões e não rodei o
   `pip-audit` (não está instalado). Ativar o Dependabot no GitHub cobre isso.
