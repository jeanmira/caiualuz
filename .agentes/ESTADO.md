# Estado do ciclo autônomo

## 13/12/2026 23h50 — montagem do ciclo

- Criados CICLO.md, FILA.md, ESTADO.md e SUGESTOES.md (vazio, para o revisor).
- Tarefas 2 e 10 já estavam feitas nesta noite (história presa à rolagem,
  escolha do município, demonstração regravada).
- Envio pendente: três commits (b72074d, 5c2ecfd e c257ba1) com os vídeos
  novos (cerca de 41 MB cada envio) não sobem; o GitHub fecha a conexão SSH
  depois de uns 2 MB. O resto já está em origin/main (3d68267). Tentar de
  novo a cada ciclo; não reescrever o histórico.
- Encerramento: nenhum ciclo novo às 06h00 ou depois.
- Próximo passo: tarefa 1 (espaços antes de links e dica do SVG).

## 14/12/2026 18h30 — tarefas 7b e 8, a pedido do autor (fora do ciclo noturno)

- 7b feita: os 11 arquivos do código do navegador cabem nos limites; a lista
  de exceções saiu do eslint.config.mjs e o npm run estrutura aceita zero
  avisos (antes, 15). Revisão independente: nada alto; os médios foram
  aplicados (hasOwn no lugar de "in", seletores conferidos pelo tipo,
  duração nula explícita no painel, testes de borda de separarProgresso).
- 8 feita: Lighthouse CI (site/lighthouserc.json, npm run lighthouse) em
  início, município, ranking e metodologia, celular simulado, mediana de
  três rodadas; desempenho 90, acessibilidade 100 e 90 kB de JavaScript
  reprovam a integração contínua.
- Para passar, duas correções de desempenho (não baixei o mínimo):
  o mapa explorável não refaz mais, ao ligar, as 399 formas e as 399
  linhas da tabela que já vêm do HTML, e as sugestões da busca só são
  criadas no foco do campo; os 167 medidores do ranking enchem pelo CSS
  (animation-timeline) em vez de um gatilho de script cada um.

**Números que mudaram (em destaque)**

| Número | Antes | Depois | Motivo |
|---|---|---|---|
| Lighthouse, página inicial, celular (README) | 96 | 94 | o 96 era de antes da página inicial nova desta madrugada; medido de novo, dava 84 a 88, e 94 depois das correções |
| Lighthouse, ranking, celular | 90 a 93 | 100 | medidores pelo CSS |
| Lighthouse, computador (README) | 100 em tudo | linha removida | não é medido pelo Lighthouse CI |
| "Páginas de leitura sem JavaScript" (README) | só o botão de tema | município e ranking têm o movimento (GSAP) | a frase estava imprecisa |

- Dependabot: o autor fez o merge dos 6 pull requests. O #6 levava o
  TypeScript ao 7, que o @astrojs/check não aceita (o npm ci falha com
  ERESOLVE). Mantive o TypeScript em ^6.0.3 no merge e o dependabot.yml
  passa a ignorar o salto de versão principal do TypeScript até o
  @astrojs/check aceitar o 7. Os outros cinco (checkout 7, cache 6,
  setup-python 7, upload-artifact 7, download-artifact 8) ficaram.
- No WSL, o chrome-launcher criava pastas "C:\Users\...\lighthouse.*" na
  pasta atual; o Lighthouse agora roda numa pasta temporária apagada no fim.
- README: selos repetidos no topo juntados numa linha só.
- Próximo: tarefa 9 (auditoria independente do repositório).

## 14/12/2026 06h07 — ENCERRAMENTO do ciclo autônomo

- Às 06h00 nenhuma tarefa estava em andamento: o ciclo 11 terminou às 05h21
  (enviado em b80570a, CI e Segurança com sucesso). Nenhum ciclo novo foi
  iniciado depois das 06h00 e o agendamento foi cancelado.
- Último commit enviado com código: b80570a; o deste registro vem em seguida.
- Feitas nesta noite: 0 (auditoria dos dados, com 0b a 0e), 1, 3, 4, 5, 6 e 7.
- Pendentes, na ordem da fila: 7b (11 arquivos do código do navegador ainda
  acima dos limites, avisos travados em 15), 8 (Lighthouse CI) e 9
  (auditoria independente do repositório).
- Para o autor conferir: os alertas do CodeQL na aba Security (a API exige
  login); os números de clima que mudaram (tabelas em destaque abaixo, nas
  entradas de 00h40, 01h25 e da auditoria); a tolerância de 2% das capturas.

## 14/12/2026 05h20 — ciclo 11, tarefa 7b (parte 1)

- verificar_site.mjs: testes de caracterização primeiro (4), depois dividido
  em funções pequenas; saiu da lista.
- municipio_da_historia.ts: dividido em funções; os 399 historia.json do
  build saíram idênticos byte a byte antes e depois; saiu da lista.
- Avisos do ESLint: 19 para 15 (--max-warnings 15). Restam 11 arquivos do
  código do navegador na lista.
- Revisão: nada alto; acrescentados testes dos ramos de script do tema, de
  script ausente e do caminho base (processo filho) e tipos de retorno.
- Enviado em b80570a; CI e Segurança: sucesso. Próximo: continuar a 7b
  (11 arquivos) ou a 8 (Lighthouse CI), se houver ciclo antes das 06h00.

## 14/12/2026 04h50 — ciclo 10, tarefa 7 (parte 2)

- ESLint (typescript-eslint) só com complexidade 8, 40 linhas por função,
  profundidade 4 e 5 parâmetros, em src/**/*.ts e scripts. Decisão: catraca.
  Os 13 arquivos que já passavam dos limites ficam numa lista explícita, como
  aviso; o resto reprova (conferido com uma função nova). Tarefa 7b na fila
  para esvaziar a lista.
- jscpd: um único bloco repetido (contadores.ts) eliminado; 0% de
  duplicação, limite de 1% na CI ("npm run estrutura").
- Verificador de links dividido em funções pequenas; testes iguais.
- Revisão: nada alto; aplicados --max-warnings 19 (função nova acima do
  limite reprova mesmo nos arquivos da lista), jscpd com limite 0, lacuna dos
  scripts em .astro registrada e ligarContadores (sem uso) removida.
- Enviado em 86cada1; CI e Segurança: sucesso. Próximo: tarefa 7b
  (refatorar os arquivos da lista) ou 8 (Lighthouse CI).

## 14/12/2026 04h20 — ciclo 9, tarefa 7 (parte 1)

- Python: ruff com C901 (máximo 8), PLR0912 e PLR0915; teste de funções de
  até 40 linhas. Decisão: ruff no lugar do radon/xenon (mesma medida, sem
  dependência nova). Refatoradas padronizar_autos_de_infracao (50 linhas) e
  _montar_metadados (47); dados reprocessados idênticos.
- axe-core em 7 páginas nos dois temas e com o painel aberto: achou um
  problema real (tabela com rolagem horizontal sem foco pelo teclado na
  página inicial). Corrigido com o componente RolagemHorizontal em todas as
  8 tabelas largas.
- Revisão: nada alto; aplicados rótulo próprio por tabela, role group, axe
  com as tabelas recolhidas abertas. Enviado em 6f0bfa3; CI e Segurança: sucesso.
- Falta (próximo ciclo): complexidade no TypeScript e duplicação.

## 14/12/2026 03h50 — ciclo 8, tarefa 6 (segurança)

- Pipeline: downloads só de dadosabertos.aneel.gov.br, portal.inmet.gov.br,
  servicodados.ibge.gov.br e www.arcgis.com (conferidos por pedidos HEAD; sem
  redirecionamento para fora). Cada salto de redirecionamento é conferido
  antes de ser seguido (hook da sessão); o endereço final também.
- _headers: Permissions-Policy, COOP, CORP e HSTS; teste mantém a CSP da meta
  igual à do _headers. Decisão: manter 'unsafe-inline' só em style-src (CSS
  embutido pelo build e atributos style; site sem entrada de usuário).
- .github/workflows/seguranca.yml: CodeQL (Python e JS/TS, security-extended)
  e gitleaks em todo o histórico; ações fixadas por hash conferido na API.
- Bloqueio registrado: baixar e rodar o binário do gitleaks localmente foi
  negado pelo modo automático; não contornei. O gitleaks roda só na CI, em
  workflow separado; se acusar falso positivo (lockfiles, dados públicos), o
  próximo ciclo cria .gitleaks.toml com allowlist por caminho.
- Enviado em 0d26da2. CI e Segurança: sucesso nos cinco jobs; o gitleaks não
  achou segredo no histórico. Os alertas do CodeQL (se houver) ficam na aba
  Security; a API deles exige login, então o autor confere por lá.
- Próximo: tarefa 7 (complexidade, duplicação, axe).

## 14/12/2026 03h25 — ciclo 7, tarefa 5 (links e texto)

- site/scripts/verificar_links.mjs: links internos e âncoras das 405 páginas
  (a cada push) e 426 externos (madrugada, cache de 7 dias; só 404/410
  reprovam; o IBGE recusa robôs com 403 e fica como aviso). Decisão: script
  próprio em vez do lychee, sem binário externo e com testes.
- site/scripts/verificar_ortografia.mjs: cspell pt-BR no texto visível de 7
  páginas, README e docs; nomes dos dados num dicionário gerado. Nenhum erro
  de português encontrado; nomes de biblioteca passaram para crases.
- Defeito achado no próprio verificador antes do envio: com caminhos fora da
  pasta ou no .gitignore, o cspell pulava os arquivos e saía com sucesso;
  agora roda da raiz e confere a contagem de arquivos lidos.
- Palavra grudada em link: já coberto desde a tarefa 1 (verificar_site.mjs).
- Revisão: nada alto; aplicados caminho base, scripts embutidos ignorados,
  codificação inválida relatada, fila contínua e cache salvo sempre.
- Enviado em 6d0652c; CI: sucesso. Próximo: tarefa 6 (segurança).

## 14/12/2026 02h50 — ciclo 6, tarefa 4 (regressão)

- site/tests/regressao.test.ts: fluxos de ranking, metodologia, página de
  Toledo e busca no celular; 10 capturas de referência (início, explorador com
  painel, município, ranking e metodologia, em 390x844 e 1440x900), pixelmatch
  com tolerância de 2%. Servidor dos testes extraído para servidor_do_site.ts.
- CI: passo "Regressão visual" e artefato com as diferenças quando falha.
  Atualização semanal: regrava as capturas com os dados novos e as registra
  junto com os dados.
- Discordância parcial com a revisão: ela sugeriu 0,5% de tolerância; mantive
  2% porque as referências foram gravadas no WSL e a CI roda em Ubuntu (sem
  o gh não dá para baixar capturas geradas na CI). Detalhes pequenos de cor
  ficam com os testes de regras e de navegador.
- Se a CI acusar diferença só de plataforma: regravar as referências e,
  se persistir, subir a tolerância com o motivo registrado aqui.
- Enviado em 3c44877; CI: sucesso, inclusive a regressão visual com as
  capturas gravadas no WSL. Próximo: tarefa 5 (links e ortografia).

## 14/12/2026 02h25 — ciclo 5, tarefa 3 (CI/CD)

- Integração contínua: push em main, pull requests, todo dia às 03:23 e
  disparo manual; pytest com cobertura mínima de 90% (97% hoje), ruff, bandit
  em src e scripts, pip-audit nos dois locks com hashes, npm audit,
  verificação de tipos (astro check, 0 erros depois de corrigir 13), testes,
  build, verificador e navegador. Ações fixadas por hash (já estavam), cache
  de pip e npm, Dependabot (pip, npm, ações), selos no README.
- Teste novo: tests/test_integracao_continua.py.
- Decisão: o Dependabot não regenera os locks do pip-compile; regeneração
  manual documentada, pip-audit diário cobre vulnerabilidades novas.
- Revisão de segurança: nada alto; ajustes aplicados (concorrência por
  evento, teste mais estrito).
- Enviado em babd700; CI com os passos novos: sucesso nos dois jobs. O
  Dependabot já rodou. Próximo: tarefa 4 (regressão visual com Playwright).

## 14/12/2026 01h50 — ciclo 4, tarefa 0e (textos); auditoria concluída

- Metodologia, página inicial e README declaram: recorte de cinco
  distribuidoras (CELESC, CERAL-DIS e CASTRO-DIS fora), códigos de município
  errados no arquivo de 2026 (usados como publicados), meses ausentes, 2026
  separado, fins de interrupção anos depois do início, "tempo bom" como "sem
  clima severo registrado", base de comparação (94% dos dias são de tempo
  bom), limites da sensibilidade, peso do indicador por mil unidades
  consumidoras e conjuntos novos. Nenhum número mudou.
- Revisão independente: nada alto; frases que diziam mais do que o verificado
  foram reescritas (o CNPJ não exclui as linhas da ESS em SP e MG; elas só não
  geram página).
- Tarefa 0 inteira [x]. Próximo: tarefa 3 (CI/CD), a primeira [ ] da fila.

## 14/12/2026 01h25 — ciclo 3, tarefa 0d (as duas medições)

**Números que mudaram (em destaque)**: uma hora do INMET só conta como medida
se a estação registrou chuva e rajada (antes bastava uma das duas). Um
registro severo de um sensor só continua valendo.

| Número | Antes | Depois | Motivo |
|---|---|---|---|
| Toledo, dias sem dado (com reservas) | 30 | 274 | a A825 raramente mede rajada e deixa de servir de reserva |
| Toledo, dias sem dado só com a A820 | 213 | 277 | dias em que a A820 mediu só um dos dois |
| Toledo, dias de clima severo / tempo bom | 123 / 2.039 | 123 / 1.795 | idem |
| Toledo, razão clima severo ÷ tempo bom | 3,61 | 3,74 | idem |
| Toledo, percentual em tempo bom | 82,1% | 79,6% | idem |
| Estado, razão com os limiares em uso | 3,41 | 3,46 | idem |
| Estado, percentual em tempo bom | 89,1% | 88,2% | idem |
| Faixa da sensibilidade, percentual em tempo bom | 78%–93% | 77%–92% | idem |
| Municípios com mais de 500 dias sem dado | 48 | 80 | idem |
| Soma dos dias de clima severo nas 399 páginas | 31.543 | 33.896 | dias em que a estação mais próxima não tinha as duas medições passam a usar a reserva, que às vezes registrou clima severo |

A revisão independente achou um defeito alto na primeira versão: a leitura
descartava dias sem nenhuma hora completa, e com isso sumiam dias severos
(Toledo caiu de 123 para 117). Corrigido com teste antes do envio.
README e ADR 0007 reescritos: a estação de reserva quase não ajuda Toledo.
A conclusão se mantém.
Enviado em 158c38f; CI: sucesso. Próximo: 0e (textos da metodologia).

## 14/12/2026 00h45 — ciclo 2 (agendado), tarefas 0b (envio) e 0c

- 0b revisada (nada alto; aplicados: aviso na metodologia, função pura com
  teste, helper do recorte, teste da constante igual no pipeline e no site) e
  enviada em ed12d7c.
- 0c: aviso dos conjuntos que começam depois de 2020 em 66 páginas, sem
  estimativa. Nenhum número mudou. Decisão: dado do próprio JSON (primeiro ano
  dos indicadores de cada conjunto), sem mudar o pipeline.
- 0c revisada (nada alto; ajustes baixos aplicados) e enviada em 503a83d; CI: sucesso.
- Próximo: 0d (exigir as duas medições para tempo bom; hora conta como medida só com chuva e rajada).

## 14/12/2026 00h40 — tarefa 0b (clima sem 2026)

**Números que mudaram (em destaque)**: as análises de clima que juntam anos
passaram a cobrir 01/01/2020 a 31/12/2025 (antes iam até 30/09/2026).

| Número | Antes | Depois | Motivo |
|---|---|---|---|
| Toledo, dias de clima severo / tempo bom | 141 / 2.294 | 123 / 2.039 | 2026 fora (formato novo do arquivo) |
| Toledo, razão clima severo ÷ tempo bom | 3,53 | 3,61 | idem |
| Toledo, percentual em tempo bom | 82,2% | 82,1% | idem |
| Estado, razão com os limiares em uso | 3,35 | 3,41 | idem |
| Faixa da sensibilidade (razão) | 2,6 a 3,6 | 2,6 a 3,7 | idem; ADR 0007 atualizado |
| Toledo, três dias com mais interrupções | 14/10/2021, 10/09/2026, 29/09/2026 | 14/10/2021, 21/03/2024, 23/10/2021 | idem |

Sem mudança: 213 dias sem dado só com a A820, 30 com as reservas, 78% a 93%.
Regressão achada pelos testes e corrigida: a legenda do ano parcial dos
gráficos do município lia o fim do período do clima e passou a dizer "dados
até 31/12/2025" para 2026; agora lê o último dia do mapa.

## 14/12/2026 00h25 — ciclo 1

**Números que mudaram (em destaque)**

| Número | Antes | Depois | Motivo |
|---|---|---|---|
| Interrupções com causa "Não classificada", Paraná, 2020 | 81,3% | 0,9% | causa lida só com hífen; ponto e vírgula, barra e "NAO-PROGRAMADA" caíam em "Não classificada" |
| Idem, 2025 (ano exibido no site) | 6,8% | 1,2% | idem |
| Municípios com mais de 20% de causa não classificada, 2020 | 360 | 0 | idem |
| Rótulos "Manutenção programada" e "Alteração programada" | — | "Manutenção" e "Alteração" | o formato de 2026 tem manutenção não programada |
| Percentual em tempo bom na página do município (Toledo) | 81,2% | 82,2% (igual ao da história) | a página dividia também pelas interrupções de dias sem dado |
| Primeiro de Maio, mesmo percentual | 16% | 88% | idem |

Não mudaram: totais por ano, DEC, FEC, ranking, 35 acima do limite, clima.
Os totais de 2025 e de 2022 ficam como os arquivos trazem, agora com o aviso
de que faltam junho da Copel (2025) e agosto da COCEL (2022); não estimei.

**Feito:** auditoria independente (docs/auditoria-dados.md); correção da causa
com teste por grafia; lista de meses sem interrupções no pipeline e aviso no
site; função única do percentual em tempo bom; testes de chaves únicas e de
números publicados; tarefa 1 (espaços antes de links, dica do SVG). Duas
revisões independentes, sem achado alto; os médios foram corrigidos.
**Push:** resolvido com taxa limitada (scripts/enviar_com_taxa_limitada.py).
CI de ce53260: sucesso.
**Discordância registrada:** o auditor sugeriu tentar baixar outra versão do
arquivo de 2025; não faço, pela regra de não baixar as bases completas.
**Próximo passo:** tarefa 0b (2026 fora das análises de clima).

## 13/12/2026 23h55 — ciclo 1 (em andamento)

- Tarefa 0 [~]: auditor independente rodando sobre data/raw e data/processed
  (relatório em /tmp/.../auditoria/relatorio.md, a incorporar em
  docs/auditoria-dados.md). Já feitos: teste dos números do README e dos ADRs
  contra os dados (site/tests/numeros_publicados.test.ts) e testes de chave
  única e ligação município–conjunto sobre data/processed
  (tests/test_dados_processados.py).
- Tarefa 1 [~] adiantada em paralelo: verificador de palavra grudada em link
  (falhava em todas as 405 páginas), espaços corrigidos; <title> dos SVGs da
  página inicial trocado por <desc>. Aguardando o revisor antes do commit do
  segundo item.
- Push: continua falhando (conexão fechada pelo GitHub no meio da
  transferência dos vídeos). Commits locais acumulados; nada foi perdido.
