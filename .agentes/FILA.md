# Fila de tarefas

Status: [ ] a fazer · [~] em andamento · [x] feita · [!] bloqueada (com motivo)

0. [x] PRIORIDADE MÁXIMA — Auditoria crítica dos dados e da análise (pode levar mais de um ciclo), com subagente auditor que não participou do pipeline:
   duplicidade (interrupções entre arquivos e anos, chaves, linhas quase idênticas; DEC/FEC, limites, compensações, municípios, conjuntos, INMET) com chave única e teste por tabela;
   datas e horários (fusos INMET UTC × ANEEL local, mesmo dia civil; início depois do fim, durações absurdas, datas fora do período, meses faltando, mudanças de formato; 2026 parcial em todos os cálculos; por que 2026 com 9 meses passa 2025 inteiro);
   cruzamento com o tempo (refazer à mão 20 dias sorteados; 213 dias sem dado; A820 e A825; conclusão só com a estação mais próxima; sensibilidade e limiares);
   coerência (DEC e FEC recalculados das interrupções × oficiais, diferenças acima de 5% explicadas; 399 municípios, 5 distribuidoras, 167 conjuntos, 35 acima do limite, Toledo 6,79 h e 7,00 h; ligação município, conjunto e IBGE; teste que compara cada número do site e do README com os dados);
   metodologia (suposições, vieses, causa × correlação, normalização; textos neutros, limitações declaradas).
   Entrega: docs/auditoria-dados.md, testes novos, correções com dados reprocessados e site atualizado. Número que mudar vai em destaque no ESTADO.md (antigo, novo, motivo); nunca ajustar para manter o resultado anterior.
   Feito no ciclo 1 (14/12/2026): auditoria completa (docs/auditoria-dados.md), causa corrigida, meses ausentes declarados, denominador do percentual unificado, testes de chaves únicas e de números publicados. Subtarefas 0b a 0e concluídas nos ciclos 2 a 4.
0b. [x] Auditoria: tirar 2026 (formato novo) do resumo de clima, da sensibilidade e dos "dias com mais interrupções", ou mostrá-lo à parte; teste que falha hoje (Toledo: 2 dos 3 primeiros dias são de 2026).
0c. [x] Auditoria: declarar nas páginas dos 59 municípios a quebra da série em 2020–2021 (conjuntos criados em 2022), detectada pelo pipeline; teste.
0d. [x] Auditoria: exigir rajada e chuva medidas para chamar o dia de tempo bom (A825 sem anemômetro em 1.028 dos 1.308 dias de tempo bom); reprocessar e registrar no ESTADO os números que mudarem (antigo, novo, motivo).
0e. [x] Auditoria: textos da metodologia e do README sobre códigos IBGE errados no arquivo de 2026, distribuidoras fora do recorte (CELESC, CERAL, CASTRO-DIS), durações acima de 30 dias, meses ausentes, base de comparação do tempo bom e limites da sensibilidade.
1. [x] Bugs vistos pelo autor, com teste para cada:
   (a) faltam espaços antes de links ("Oranking", "nametodologia"); procurar todos os casos no site;
   (b) ao passar o mouse no mapa da história aparece a descrição longa para leitor de tela (o `<title>` do SVG vira dica do navegador e sai da tela); manter a descrição acessível (aria-label, desc ou texto só para leitor de tela) sem aparecer como dica.
   Feita em 13/12/2026: verificador de palavra grudada em link (falhava nas 405 páginas), espaços corrigidos, <desc> no lugar de <title>, revisão independente aplicada.
2. [x] Página inicial: mapa sempre colorido (máximo de 55% de escurecimento, com teste), cenas presas à rolagem com scrub nos dois sentidos e snap, Toledo fora da página inicial com a busca "Escolha seu município" e o clique no mapa, ?municipio= no endereço, botão "Ver o Paraná inteiro" e aviso de movimento reduzido com "Ativar animações nesta página". Feita em 13/12/2026 (commits 1358a82 a c257ba1).
3. [x] CI/CD: pull requests, push em main e execução agendada toda madrugada; pytest com cobertura mínima de 90%, ruff, bandit, pip-audit, npm audit, verificação de tipos do TypeScript, testes do site, build e verificador; cache de dependências, ações fixadas por hash, Dependabot (pip, npm, actions), selos no README; conferir com gh run list (ou a API do GitHub) e consertar se falhar.
4. [x] Testes de regressão: Playwright contra o build de produção (início, mapa, busca, painel, página de município, ranking, metodologia) e capturas de referência com tolerância, no celular e no computador.
5. [x] Links e texto: verificador de links internos e externos sobre o build (com cache e tolerância a sites lentos do governo); ortografia pt-BR com cspell e dicionário do projeto; verificador de palavra grudada em link. Corrigir o que encontrar.
6. [x] Segurança: CodeQL (Python e JavaScript), gitleaks no workflow, revisão da política de segurança de conteúdo, lista de domínios permitidos nos downloads do pipeline.
7. [x] Qualidade e estrutura: limite de complexidade (radon ou xenon no Python, regra equivalente no TypeScript), detecção de duplicação, refatoração das funções longas, testes de acessibilidade com axe nas páginas principais.
   Feito no ciclo 9: complexidade no Python (ruff C901, máximo 8), funções de até 40 linhas (teste), duas refatorações, axe. Falta: regra de complexidade no TypeScript e detecção de duplicação.
7b. [x] Refatorar os 13 arquivos do site que ainda passam dos limites de tamanho e complexidade (lista ARQUIVOS_AINDA_ACIMA_DOS_LIMITES em site/eslint.config.mjs), tirando cada um da lista; começar por verificar_site.mjs (complexidade 17) e municipio_da_historia.ts (15).
    Ciclo 11: verificar_site.mjs e municipio_da_historia.ts feitos (avisos de 19 para 15). Restam 11 arquivos, todos do código do navegador.
    Feita em 14/12/2026 (tarde): os 11 restantes; lista de exceções removida e --max-warnings 0.
8. [x] Lighthouse CI com mínimos (desempenho 90, acessibilidade 100) e limite de 90 kB comprimidos de JavaScript na página inicial.
   Feita em 14/12/2026 (tarde): quatro páginas na integração contínua; início 94, as outras 100, depois de duas correções de desempenho.
9. [ ] Auditoria independente: um subagente lê o repositório inteiro como um líder técnico avaliando um candidato, lista problemas por gravidade (dados, métodos, código, testes, documentação, README) e os relevantes viram tarefas.
10. [x] Demonstração: demo-completa.mp4 (1 min 30 s, 1920 x 1080), demo-readme.gif (24,7 s, 6,9 MB) e demo-celular.mp4 (37,8 s), gravados do build com cursor visível; demo-linkedin.mp4 apagado; GIF no topo do README com o link "Ver demonstração completa". Feita em 13/12/2026.
