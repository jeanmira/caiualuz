# Fila de tarefas

Status: [ ] a fazer · [~] em andamento · [x] feita · [!] bloqueada (com motivo)

1. [ ] Bugs vistos pelo autor, com teste para cada:
   (a) faltam espaços antes de links ("Oranking", "nametodologia"); procurar todos os casos no site;
   (b) ao passar o mouse no mapa da história aparece a descrição longa para leitor de tela (o `<title>` do SVG vira dica do navegador e sai da tela); manter a descrição acessível (aria-label, desc ou texto só para leitor de tela) sem aparecer como dica.
2. [x] Página inicial: mapa sempre colorido (máximo de 55% de escurecimento, com teste), cenas presas à rolagem com scrub nos dois sentidos e snap, Toledo fora da página inicial com a busca "Escolha seu município" e o clique no mapa, ?municipio= no endereço, botão "Ver o Paraná inteiro" e aviso de movimento reduzido com "Ativar animações nesta página". Feita em 13/12/2026 (commits 1358a82 a c257ba1).
3. [ ] CI/CD: pull requests, push em main e execução agendada toda madrugada; pytest com cobertura mínima de 90%, ruff, bandit, pip-audit, npm audit, verificação de tipos do TypeScript, testes do site, build e verificador; cache de dependências, ações fixadas por hash, Dependabot (pip, npm, actions), selos no README; conferir com gh run list (ou a API do GitHub) e consertar se falhar.
4. [ ] Testes de regressão: Playwright contra o build de produção (início, mapa, busca, painel, página de município, ranking, metodologia) e capturas de referência com tolerância, no celular e no computador.
5. [ ] Links e texto: verificador de links internos e externos sobre o build (com cache e tolerância a sites lentos do governo); ortografia pt-BR com cspell e dicionário do projeto; verificador de palavra grudada em link. Corrigir o que encontrar.
6. [ ] Segurança: CodeQL (Python e JavaScript), gitleaks no workflow, revisão da política de segurança de conteúdo, lista de domínios permitidos nos downloads do pipeline.
7. [ ] Qualidade e estrutura: limite de complexidade (radon ou xenon no Python, regra equivalente no TypeScript), detecção de duplicação, refatoração das funções longas, testes de acessibilidade com axe nas páginas principais.
8. [ ] Lighthouse CI com mínimos (desempenho 90, acessibilidade 100) e limite de 90 kB comprimidos de JavaScript na página inicial.
9. [ ] Auditoria independente: um subagente lê o repositório inteiro como um líder técnico avaliando um candidato, lista problemas por gravidade (dados, métodos, código, testes, documentação, README) e os relevantes viram tarefas.
10. [x] Demonstração: demo-completa.mp4 (1 min 30 s, 1920 x 1080), demo-readme.gif (24,7 s, 6,9 MB) e demo-celular.mp4 (37,8 s), gravados do build com cursor visível; demo-linkedin.mp4 apagado; GIF no topo do README com o link "Ver demonstração completa". Feita em 13/12/2026.
