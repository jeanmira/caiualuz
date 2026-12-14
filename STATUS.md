# STATUS

Atualizado em 13/12/2026.

## Resumo

O site cobre o Paraná inteiro (399 municípios, cinco distribuidoras) e a página
inicial conta a história em rolagem, de todo o estado até Toledo. O repositório
está no GitHub (`jeanmira/caiualuz`); a rodada mais recente (abaixo) está só
em commits locais. O site não foi publicado.

- Testes do pipeline: 199 passando, cobertura de 97%.
- Testes do site: 22 de regras do mapa e 23 do site construído e do navegador
  (Chromium, pelo Playwright).
- `npm audit`: 0 vulnerabilidades. `pip-audit`: nenhuma conhecida. `bandit`:
  nenhum aviso.

Para ver o site:

```bash
export PATH=$HOME/.nvm/versions/node/v22.24.0/bin:$PATH   # veja "Node 22" abaixo
cd site && npm ci && npm run build && npm run preview     # http://localhost:4321
```

## Terceira rodada: portfólio, novo visual com GSAP e demonstração (13/12/2026)

**Ponto de partida conferido:** o push anterior estava feito (`05fb030` era
igual a `origin/main`), com "35 dos 167", sem autos de outros estados e com a
licença ODbL dos dados. Esta rodada ficou **só em commits locais, sem push**.

### Parte 1: portfólio com licença comercial

- Rascunhos de venda de relatórios movidos para `docs/juridico/arquivo/`;
  nada sobre relatórios pagos no README nem no roteiro.
- Código segue sob PolyForm Noncommercial 1.0.0; dados derivados da ANEEL sob
  ODbL 1.0 (`LICENSE-DATA.md`).
- README com a seção "Licença comercial" e `docs/juridico/modelo-licenca-comercial.md`
  (rascunho de contrato, para revisar com advogado; cobre só o código).
- `LEGAL_REVIEW.md` atualizado com a decisão e com o novo visual (fontes
  próprias, armazenamento do tema, licença do GSAP).

### Parte 2: front-end com GSAP

- **Página inicial em rolagem**, com Toledo como fio condutor: abertura que
  acende letra por letra (SplitText), contador de 3.458.029 interrupções
  registradas no estado (dado novo do pipeline, que conta cada conjunto uma
  vez), mapa preso na tela com quatro passos (estado em onda, 35 dos 167
  conjuntos acima do limite com hachura, zoom em Toledo com DEC e FEC, linha do
  tempo ano a ano), clima severo x tempo bom em Toledo com barras desenhadas
  pela rolagem (DrawSVG), o mapa livre com entrada em levas e, abaixo, todas as
  análises que já existiam (nada foi removido).
- Cada passo é uma função (`mostrarEstado`, `destacarConjuntosAcimaDoLimite`,
  `aproximarMunicipio`, `animarLinhaDoTempo`) chamada nos dois sentidos da
  rolagem. O D3 continua desenhando tudo na construção.
- **Decisão minha:** o mapa fica preso com `position: sticky` em vez do `pin`
  do ScrollTrigger. O efeito é o mesmo, sem mexer na rolagem, e funciona sem
  JavaScript e com movimento reduzido (`docs/adr/0004`).
- **Tema:** página inicial sempre escura; páginas de leitura claras por
  padrão, com tema escuro que segue o sistema e botão que troca sem recarregar
  (a escolha fica no navegador; a política de privacidade diz isso).
- **Escala Inferno** em todo o site, inclusive nas séries dos gráficos;
  acento único no extremo claro, sempre com hachura, contorno ou rótulo junto.
- **Tipografia** Fraunces (títulos e números) e Public Sans (texto), servidas
  pelo próprio site; corpo de 17 a 18 px, coluna de 41 rem.
- **Movimento leve** nas páginas de município e de ranking: título com
  SplitText, números que contam, colunas que crescem, linhas de limite
  desenhadas e medidores do ranking. O GSAP carrega só nessas páginas e na
  inicial; as de leitura não carregam JavaScript além do botão de tema.
- **Movimento reduzido:** nada se move; o mapa da história troca de passo sem
  transição; números e títulos já aparecem prontos (testado).
- **Sem JavaScript:** a página inicial é lida inteira, com o mapa estático no
  resumo e todos os números nos passos (testado).
- Nova página **Sobre o projeto**; o nome do site passou a ser "Caiu a Luz".
- Metodologia e passo da linha do tempo avisam que em 2026 a ANEEL mudou o
  formato do arquivo de interrupções. **Observação para você:** os 9 meses de
  2026 já somam mais interrupções que 2025 inteiro (526 mil x 524 mil). Conferi
  que não é contagem dupla (só 10 interrupções aparecem em dois municípios);
  pode ser efeito do formato novo. O site mostra os números como publicados.

### Números de qualidade

| Item | Resultado |
|---|---|
| JavaScript da página inicial (gzip) | **77 kB** (mapa e D3 26 kB, GSAP e plugins 49 kB, coreografia 2 kB); limite de 90 kB verificado por teste |
| JavaScript das páginas de município e ranking | 50 kB |
| Páginas de leitura | nenhum módulo; só `tema.js` (1 kB) |
| Lighthouse, inicial, celular simulado | desempenho 96, acessibilidade 100, boas práticas 100, SEO 100 (LCP 2,4 s, CLS 0,001) |
| Lighthouse, inicial, computador | 100 / 100 / 100 / 100 |
| Lighthouse, Toledo, celular | 99 / 100 / 100 / 100 |
| Lighthouse, metodologia, celular | 100 de desempenho e de acessibilidade |
| Testes | pytest 209 (cobertura 97%); site 40 de regras e 37 no site construído e no navegador; verificador com 408 páginas sem problemas |
| Larguras testadas | 375, 768 e 1440 px, sem rolagem lateral |

### Contraste e daltonismo

Relatório completo em `docs/acessibilidade-das-cores.md` (gerado por
`npm run cores`, com as contas testadas em `site/src/cores/`).

- **Texto, WCAG AA (4,5:1):** passa em todos os pares dos três fundos. Menor
  valor: texto secundário no tema claro, 7,1:1. Links: 9,7:1 (claro) e 12,2:1
  (escuro). Títulos em "luz" sobre a noite: 18,9:1.
- **Séries dos gráficos (3:1):** 9,7 e 3,6 no tema claro; 12,2 e 3,9 no escuro.
- **Mapa, seis faixas da Inferno** simuladas em visão normal, protanopia,
  deuteranopia, tritanopia e tons de cinza: a ordem das faixas se mantém em
  todas; a menor distância perceptual entre vizinhas é 8,9 (protanopia; 14,5
  em visão normal e 11,4 em cinza).
- **Limite conhecido:** a faixa mais escura fica a 1,6:1 do fundo. Por isso há
  contorno em cada município e todo valor está também em texto (dica, rótulo e
  tabela).

### Parte 3: portfólio

- README reescrito como estudo de caso: GIF no topo, problema, solução,
  arquitetura (diagrama), decisões, desafios, números de qualidade, e as seções
  de fontes, metodologia, limitações, licença e aviso legal mantidas.
- Sete registros de decisão em `docs/adr/`, incluindo cores e temas com as
  referências.
- Integração contínua em `.github/workflows/integracao-continua.yml` (pytest,
  ruff, bandit, testes e verificação do site, Playwright) a cada push, com selo
  no README. **Ainda não rodou**, porque não houve push.

### Parte 4: demonstração

Arquivos em `docs/capturas/`, gerados por `npm run demonstracao` (roteiro em
`site/scripts/gravar-demonstracao/`):

| Arquivo | Resultado |
|---|---|
| `demo-readme.gif` | 960 px, 29,5 s, 7,2 MB, **10 quadros por segundo** |
| `demo-linkedin.mp4` | H.264, 1920 x 1080, 30 qps, sem áudio, 32,5 s (1 s de título + 29,5 s + 2 s com o link do repositório), 8,3 MB |
| `demo-celular.mp4` | H.264, 390 x 844, 30 qps, 29,6 s, 2,5 MB |

- Com 12 quadros por segundo o GIF passava de 8 MB; seguindo a regra pedida,
  reduzi os quadros, sem mexer na largura.
- O vídeo de celular saiu na resolução de CSS (390 x 844), não na densidade 2x:
  o screencast do Chromium sem interface entrega os quadros assim.
- O ffmpeg do sistema não existe nesta máquina; usei um ffmpeg com libx264
  instalado num ambiente temporário (`pip install imageio-ffmpeg`). O comando
  está em `docs/DESENVOLVIMENTO.md`.
- Capturas estáticas novas: `historia-computador.png`, `historia-celular.png`,
  `toledo-leitura-claro.png` e as do mapa livre (`computador-*`, `celular-*`).

### Revisões do ECC

TDD em cada parte (teste gravado antes do código), revisão de Python, de
segurança e de TypeScript no fim.

- **Segurança:** nada crítico nem alto. `npm audit` zerado; nenhuma
  requisição a terceiros; o único armazenamento é a escolha de tema. Itens
  baixos aplicados: leitura defensiva da caixa do zoom e tratamento de erro no
  servidor da gravação. Sugestão para depois do push: exigir aprovação para a
  integração contínua rodar em pull requests de quem contribui pela primeira
  vez (configuração do GitHub).
- **Python:** nada alto. Corrigidos três médios: a lista de órgãos
  fiscalizadores é validada (texto solto ou lista vazia são recusados), as
  siglas são comparadas sem espaços e sem diferença de caixa, e a falta da
  coluna `SigAgenteFiscalizador` dá erro claro.
- **TypeScript:** dois altos, corrigidos com teste: o mapa da história agora é
  restaurado quando a preferência de movimento muda com a página aberta, e os
  números que contam nas páginas de município têm cópia para leitor de tela
  (antes seriam lidos como "0"). Também corrigidos: contador que não começava
  se a página abrisse abaixo dele, troca só das classes de cor dos municípios,
  faixas vazias, história como `<section>` com só o mapa como figura, botão de
  tema que acompanha a mudança do sistema.

### O que depende de você

1. **Push** dos commits locais desta rodada (não fiz, como pedido). Depois do
   push, conferir a primeira execução da integração contínua na aba Actions.
2. **Publicar o site** (o workflow de publicação continua desligado) e então
   pôr o link no topo do README.
3. Rever o tom da página inicial e as decisões de design marcadas como minhas
   (sticky no lugar de pin; GIF a 10 qps; GSAP também nas páginas de município
   e ranking).
4. Pendências jurídicas de antes: termos de uso do IBGE, lista "levar a um
   advogado humano" do `LEGAL_REVIEW.md` (agora com o modelo de licença
   comercial), e-mail de contato opcional.
5. A observação sobre o volume de 2026 (acima), se quiser investigar com a
   ANEEL.

## Segunda rodada da revisão jurídica e publicação (13/12/2026)

Enviado ao GitHub (`origin/main`). Último commit de código enviado:
`eb5bc8b`. Sem force push e sem reescrever histórico.

- **Autos de infração:** só os lavrados pela ANEEL contra distribuidoras que
  atuam somente no Paraná (Copel Distribuição, Cocel, Pacto Energia PR): 7
  autos, antes 12. Saíram os 5 da agência de São Paulo. Como o arquivo não
  informa o estado de cada auto, também não entra nenhum auto da Energisa
  Sul-Sudeste nem da CPFL Santa Cruz (configurável em `config/projeto.toml`:
  `atua_somente_no_estado` e `[autos_de_infracao]`). Mudança registrada na
  página de correções.
- **ODbL:** `LICENSE-DATA.md` põe os dados derivados da ANEEL sob ODbL 1.0, com
  o crédito; README e metodologia separam essa licença da do código (PolyForm
  Noncommercial). Todo gráfico com dados da ANEEL e o rodapé de todas as
  páginas trazem "Contém dados da ANEEL, disponibilizados sob a licença ODbL
  1.0"; o verificador do site recusa página ou figura sem o aviso. Os rascunhos
  de venda dizem que se vende o relatório pronto, não a base.
- **INMET:** a frase "o uso e aplicação desses dados é de responsabilidade do
  usuário" foi conferida na notícia do INMET de 26/06/2024 e citada com link
  na metodologia, no README e no LICENSE-DATA.md.
- **Contato:** issues do GitHub, prazo de 10 dias úteis, e o campo
  `EMAIL_DE_CONTATO` (vazio) em `site/src/configuracao_do_site.ts`.
- **Verificação:** 202 testes do pipeline, 22 de regras do mapa, 23 do site e
  do navegador; `npm run verificar` com 407 páginas sem problemas. "ARSESP" só
  aparece no código do filtro, nos testes dele e na revisão jurídica; "167
  conjuntos" só na descrição do erro antigo, no STATUS e na revisão jurídica.
- **No GitHub:** a frase da página inicial está corrigida no código-fonte
  (`site/src/pages/index.astro` calcula "35 dos 167" na construção do site; o
  número aparece no site construído, que ainda não está publicado), e
  `data/processed/distribuidoras.json` não tem autos de outros estados.

**Depende de você:**

1. Publicar o site (o workflow de publicação continua desligado).
2. Criar um e-mail do projeto, se quiser, e preencher `EMAIL_DE_CONTATO`.
3. Conferir os termos de uso do IBGE (o portal bloqueou o acesso automatizado).
4. Levar a um advogado a lista do fim do `LEGAL_REVIEW.md`, agora com a questão
   da ODbL.
5. As verificações pessoais da seção 6 do `LEGAL_REVIEW.md` (contrato de
   trabalho, formalização, INPI).

## Revisão jurídica (13/12/2026)

Detalhes em [LEGAL_REVIEW.md](LEGAL_REVIEW.md). Resumo:

- Corrigido um erro de fato na página inicial: o texto dizia que, em 2025,
  "eram 167 conjuntos" com DEC acima do limite; eram 35 de 167.
- Novas páginas, com link no rodapé de todas: correções e manifestações (com
  registro público), termos de uso e privacidade. O site passou de 404 para 407
  páginas.
- Metodologia: licença de cada fonte, CNPJ de cada distribuidora e aviso de que
  auto de infração não é decisão final.
- README: "Aviso legal" e frases reescritas em linguagem descritiva.
- Rascunhos para a venda de relatórios em `docs/juridico/` (não publicados).
- Testes: 200 do pipeline, 22 de regras do mapa, 23 do site construído e do
  navegador. `npm run verificar` agora exige os links legais em todas as páginas.

Pendências da revisão (decisões suas): push das correções; manter ou separar
os autos de infração da agência de São Paulo; confirmar o prazo de 10 dias úteis
para responder pedidos de correção; termos de uso do IBGE (portal bloqueou o
acesso automatizado); lista "levar a um advogado humano" no fim do
LEGAL_REVIEW.md.

## Pontos em que parei ou que dependem de você

1. **Licença do INMET (continua pendente).** O portal de dados históricos não
   informa a licença. Não encontrei proibição de uso, então segui; confirme
   antes de publicar.
2. **Seu e-mail pessoal está no autor de todos os commits.** Para ocultar seria
   preciso reescrever o histórico antes do primeiro `push`. Não mexi.
3. **Node 22 pelo nvm.** O Node 22.24.0 já estava instalado no nvm e o projeto
   tem `.nvmrc`. Mas `nvm use` falha nesta máquina porque o seu `~/.npmrc` tem a
   opção `prefix`, que o nvm recusa. O arquivo fica fora do projeto, então não
   alterei. Duas saídas: usar o `export PATH=...` acima em cada terminal, ou
   remover a linha `prefix` do `~/.npmrc` (ou rodar
   `nvm use --delete-prefix v22.24.0`).
4. **Os workflows do GitHub nunca rodaram** (não há repositório remoto). Agora
   eles também instalam o Chromium e rodam os testes do mapa. Trate como não
   testados.
5. **Contorno dos conjuntos no workflow semanal.** O arquivo
   `data/processed/malha_dos_conjuntos.geojson` não é refeito toda semana: a
   base da ANEEL muda uma vez por ano e pesa 2 GB. Para atualizar, troque os
   identificadores em `[[bases_geograficas]]` e rode
   `python -m cadealuz conjuntos`.

## Parte 1: correções de metodologia

### 1. Dias sem medição do INMET

Conferi: os 213 dias em que a A820 não mediu **já estavam** como "sem dado", fora
das duas categorias. Não havia erro nos números publicados antes. O que mudou é
que agora o site mostra quantos dias ficaram sem dado (na página do município,
na página de clima e na metodologia).

### 2. Segunda estação

Quando a estação mais próxima não mediu ao menos 18 horas no dia, vale a
seguinte: até 3 estações, a até 100 km (`[estacoes_meteorologicas]` em
`config/projeto.toml`; dá para fixar a lista de um município à mão). A página de
cada município lista as estações, a distância e em quantos dias cada uma valeu.

Cascavel não tem estação automática do INMET. Para Toledo, a segunda mais
próxima é a A825, em Goioerê, a 94 km.

**Toledo, de 01/01/2020 a 30/09/2026 (interrupções não programadas):**

| | Antes (só A820, 31 km) | Depois (A820 + A825) |
|---|---|---|
| Clima severo | 138 dias, 7.693 interrupções, 55,7 por dia | 141 dias, 7.813 interrupções, 55,4 por dia |
| Tempo bom | 2.114 dias, 32.828 interrupções, 15,5 por dia | 2.294 dias, 36.004 interrupções, 15,7 por dia |
| Sem dado | 213 dias, 3.838 interrupções | 30 dias, 542 interrupções |

A A820 valeu em 2.252 dias e a A825 em 183. A conclusão para Toledo não muda:
cerca de 3,5 vezes mais interrupções por dia em clima severo, e a maior parte
das interrupções (82%) em dias de tempo bom.

No estado, os dias de conjunto sem dado caíram de 119.924 para 26.105, de um
total de 421.515.

### 3. Análise de sensibilidade

Nove combinações (chuva de 30, 40 e 50 mm; rajada de 50, 60 e 70 km/h), com os
171 conjuntos que têm município paranaense, cada um contado uma vez. Tabela na
página de metodologia e, por município, na página de cada um.

| Chuva | Rajada | Por dia em clima severo | Por dia em tempo bom | Razão | Em tempo bom |
|---|---|---|---|---|---|
| 30 mm | 50 km/h | 16,4 | 6,4 | 2,6 | 78% |
| 30 mm | 60 km/h | 19,6 | 6,6 | 3,0 | 85% |
| 30 mm | 70 km/h | 20,0 | 6,8 | 3,0 | 88% |
| 40 mm | 50 km/h | 16,9 | 6,5 | 2,6 | 80% |
| 40 mm | 60 km/h | 21,2 | 6,7 | 3,1 | 88% |
| 40 mm | 70 km/h | 22,4 | 6,9 | 3,2 | 91% |
| 50 mm | 50 km/h | 17,2 | 6,5 | 2,6 | 82% |
| **50 mm** | **60 km/h** (em uso) | 22,8 | 6,8 | 3,4 | 89% |
| 50 mm | 70 km/h | 25,4 | 7,0 | 3,6 | 93% |

A conclusão se mantém nas nove: de 2,6 a 3,6 vezes mais interrupções por dia em
clima severo, e de 78% a 93% das interrupções em dias de tempo bom.

### 4. Desempenho

Cada arquivo anual de interrupções é lido uma única vez. O pipeline do estado
inteiro leva cerca de 3 minutos e usa perto de 3 GB de memória.

### 5. Estado inteiro e todas as distribuidoras

- 399 municípios, todos com página. Nenhum ficou sem dados.
- Cinco distribuidoras (`[[distribuidoras]]` em `config/projeto.toml`), com 194
  conjuntos elétricos: Copel Distribuição (178), CPFL Santa Cruz (8), Energisa
  Sul-Sudeste (5), Cocel (2) e Pacto Energia PR (1). No ranking de 2025 há 167
  conjuntos; os outros 27 foram extintos ou não têm o ano completo.
- Sobre a sua pergunta: os três municípios fora da Copel que faltavam eram
  Jacarezinho, Ribeirão Claro e Barra do Jacaré, atendidos pela CPFL Santa Cruz
  (a ANEEL a registra com a sigla "CPFL Jaguari"). Entraram, junto com os das
  outras três distribuidoras.
- Os conjuntos de cada município não são mais escritos à mão: saem dos arquivos
  de interrupções de 2026 em diante, que informam o município. Valem os
  conjuntos com mais interrupções no município, até somarem 80%.
- Registros residuais de distribuidoras de outros estados em municípios de
  divisa ficam de fora (nunca são a distribuidora principal do município).

## Parte 2: mapa interativo

- O SVG é desenhado na construção do site com o `d3-geo`. Sem JavaScript o mapa
  aparece pintado e cada município é um link para a sua página (há teste disso).
- No navegador: três indicadores com botões grandes, linha do tempo com botão
  de reproduzir, busca com sugestões e sem acento, dica ao passar o mouse ou
  focar, zoom até o município com painel lateral (gaveta no celular), números
  que contam até o valor, gráfico pequeno da série anual, "Paraná inteiro" e Esc
  para voltar, pinça e arraste no celular, roda do mouse no computador.
- Transições de até 300 ms; com `prefers-reduced-motion`, nenhuma (os dois
  casos têm teste).
- Teclado e leitor de tela: cada município é um link com rótulo (nome, valor,
  indicador e ano), há um atalho para pular o mapa e uma tabela com os mesmos
  dados logo abaixo.
- Bibliotecas: `d3-geo`, `d3-zoom`, `d3-selection`, `d3-transition`,
  `d3-scale`, `d3-scale-chromatic`, `d3-interpolate` e `topojson-client` (mais
  `topojson-server` e `topojson-simplify` só na construção). Nada de Plotly,
  Mapbox, MapLibre ou Leaflet, e nenhuma chave de API.
- Malha: API de malhas do IBGE, em TopoJSON, simplificada na construção.

**Tamanho da página inicial (comprimido com gzip):**

| Arquivo | Tamanho |
|---|---|
| JavaScript | 26,3 kB (meta: até 50 kB; há teste que falha se passar) |
| HTML, com o SVG e a tabela | 48,8 kB |
| Dados do mapa (`mapa/dados.json`) | cerca de 29 kB |
| Camada de conjuntos (`mapa/conjuntos.json`) | cerca de 27 kB, só baixada ao clicar |

**Camada por conjunto elétrico.** A ANEEL publica a geometria na BDGD, um
arquivo por distribuidora e por ano. Baixei as cinco bases de 31/12/2025; os 167
conjuntos do ranking de 2025 têm contorno. A camada mostra DEC e FEC como
percentual do limite, com faixas fixas (100% é o limite). O serviço de mapas do
SIGEL está parado em 2020 e não foi usado.

**Cores.** Escala sequencial YlOrRd no tema claro e Inferno no escuro, em seis
faixas com número parecido de municípios. A luminosidade cai de forma regular
de uma faixa para a outra (0,84 a 0,05 no claro; 0,03 a 0,89 no escuro), então a
ordem continua legível para quem não distingue vermelho de verde. Não fiz teste
com simulador de daltonismo nem com pessoas; o valor também está na dica, no
rótulo e na tabela.

**Capturas de tela** (em `docs/capturas/`):

- `computador-1-mapa.png`, `computador-3-toledo.png`,
  `computador-4-conjuntos.png`, `computador-escuro-1-mapa.png`
- `celular-1-mapa.png`, `celular-3-toledo.png`

**Limite do mapa por município:** municípios que dividem os mesmos conjuntos
aparecem com valores iguais, porque a ANEEL apura por conjunto. Está dito na
página e na metodologia.

## Parte 3: dependências

- Astro 7.5.1 com Node 22.24.0 (`.nvmrc`). `npm audit` zerado.
- `requirements.lock` e `requirements-dev.lock` com hash de cada pacote
  (`pip-compile`). `pip-audit` instalado no ambiente do projeto e sem achados.

## Revisões do ECC

Usei o `tdd-workflow` (teste gravado em commit antes do código) e, no fim, os
agentes de revisão de Python, de segurança e de TypeScript.

**Segurança:** nada crítico nem alto. Corrigido: teto para o tamanho
descompactado da base geográfica; guarda de caminho do servidor usado nos
testes. A política de segurança de conteúdo passou a aceitar scripts só do
próprio site (`script-src 'self'`), sem script embutido.

**TypeScript:** três achados altos, todos corrigidos e com teste: cliques
seguidos na camada de conjuntos desenhavam tudo em dobro; `TouchEvent` não
existe em navegador de computador sem toque e quebraria o arraste; com o mapa
ampliado, o foco do teclado podia ir para um município fora da vista.

**Python:** um achado alto corrigido (um contorno vazio derrubava o comando
`conjuntos`). Dois de método que mudaram números:

- Uma estação distante que mediu o dia inteiro apagava um registro severo da
  estação mais próxima que tivesse medido poucas horas (268 casos em 410 mil
  dias). Agora o registro da mais próxima vale. Em Toledo: de 140 para 141 dias
  de clima severo.
- Dois conjuntos da CPFL têm mais interrupções em Ourinhos (SP) e ficavam fora
  da análise estadual. Agora entram pelo município paranaense (de 169 para 171
  conjuntos).

**Ficou sem corrigir (baixo risco, anotado para depois):**

- Lista de domínios permitidos nos downloads (hoje só exijo `https`).
- A roda do mouse sobre o mapa amplia em vez de rolar a página. É o que você
  pediu, mas o mapa ocupa boa parte da tela no computador; se incomodar, dá
  para exigir Ctrl.
- A análise de sensibilidade reaproveita a escolha de estação feita com os
  limiares em uso. Com limiares menores, um registro parcial da estação mais
  próxima entre 30 e 50 mm pode não ser considerado. O efeito é da ordem de
  0,1% dos dias.
- No começo de cada ano, a ligação entre município e conjunto se apoia em
  poucas semanas de dados de interrupções.
- `ligarMapa`, em `site/src/mapa/cliente/principal.ts`, é uma função longa
  (estado compartilhado por vários manipuladores de evento). Funciona e está
  testada, mas foge da regra de funções pequenas.
- Nomes de municípios de outros estados aparecem na lista de municípios de
  conjuntos de divisa, sem a sigla do estado.

## Decisões minhas que você deve revisar

1. **Limiares de clima severo** (60 km/h ou 50 mm): continuam sendo escolha do
   projeto; a análise de sensibilidade mostra o efeito.
2. **Regra dos 80%** para escolher os conjuntos de cada município.
3. **Até 3 estações a até 100 km.** Uma estação a 94 km descreve pior o tempo
   em Toledo do que a de 31 km; a alternativa era deixar o dia sem dado.
4. **Página "Seus direitos":** os links da Copel estão identificados como tal;
   para as outras distribuidoras o texto remete aos canais próprios de cada
   uma, sem links, porque não os conferi um a um.
5. **Nome do projeto:** o repositório e o README dizem "Caiu a Luz"; o site e o
   pacote Python ainda dizem "Cadê a luz?" e `cadealuz`. Não renomeei.

## Histórico

A primeira versão (só Toledo, sem JavaScript) está descrita no `PLAN.md`,
seções 1 a 5. O que mudou nesta versão está na seção 6.
