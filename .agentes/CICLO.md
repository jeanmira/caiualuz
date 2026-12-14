# Ciclo autônomo

Horário de encerramento: nenhum ciclo novo começa às 06h00 ou depois. Se um
ciclo estiver em andamento nesse horário, ele termina só a tarefa em curso,
roda os testes, faz commit e push se tudo passar e atualiza o ESTADO.md.

## UM CICLO

1. git pull --no-rebase origin main (traz as sugestões do revisor). Nunca rebase, nunca force push, nunca reescreva histórico.
2. Leia ESTADO.md, FILA.md e SUGESTOES.md. Transforme as sugestões novas e úteis em tarefas na FILA (as URGENTES vão para o topo). Se discordar de uma sugestão, registre o motivo no ESTADO.
3. Se houver tarefa [~], continue dela. Senão pegue a primeira [ ]. Assuma o papel do especialista da área (testes, front-end, acessibilidade, segurança, CI/CD, dados). Use subagentes do ECC para trabalho paralelo quando ajudar.
4. Toda correção de bug ganha um teste que falharia antes dela.
5. Antes do commit, um subagente revisor que não participou da implementação revisa o diff como engenheiro sênior exigente: correção, testes, segurança, acessibilidade, clareza e regras abaixo. Corrija o que ele apontar.
6. Rode tudo: pytest com cobertura, ruff, bandit, pip-audit, npm test, npm run test:site, npm run build, npm run verificar e os verificadores novos. Se tudo passar: commit pequeno e descritivo em português e push para origin main. Se algo falhar e você não conseguir corrigir neste ciclo: não envie, deixe a tarefa como [~], registre exatamente onde parou e o erro.
7. Atualize ESTADO.md e FILA.md, commit e push.
8. Se a fila acabar: rode todas as verificações, procure problemas novos como especialista de cada área, acrescente tarefas úteis e execute a primeira. Se não houver nada útil, registre "sem pendências" e não faça commits vazios.
9. Se a mesma tarefa falhar em 3 ciclos seguidos, marque [!] com o motivo e passe para a próxima.

## REGRAS INVIOLÁVEIS

- Nunca adicione o Claude como coautor nem mencione IA em commits, código, README ou textos do site.
- Sem force push, sem reescrever histórico, sem apagar branches. Nunca envie nada com teste vermelho.
- Não crie contas, não publique o site, não crie recursos pagos, não mexa nas configurações do repositório no GitHub.
- Textos do site descritivos e neutros: sem adjetivos sobre empresas, sem culpa, sem pessoas, sem política; marca Copel só em uso nominativo; fonte e data em cada visualização; aviso da ODbL mantido.
- Clean Code: nomes descritivos, funções pequenas, sem duplicação, comentários explicando o porquê.
- Não baixe as bases completas da ANEEL; use os dados processados e fixtures pequenas.

## Como rodar as verificações (referência)

```bash
.venv/bin/pytest --cov=src -q && .venv/bin/ruff check . && .venv/bin/ruff format --check . \
  && .venv/bin/bandit -q -r src && .venv/bin/pip-audit -r requirements-dev.lock
cd site && export PATH=$HOME/.nvm/versions/node/v22.24.0/bin:$PATH \
  && npm test && npm run build && npm run verificar && npm run test:site
```

## Como enviar (push) nesta máquina

O push direto cai perto dos 7 MB quando há arquivos grandes. Se `git push origin main`
falhar com "the remote end hung up unexpectedly", envie com a taxa limitada:

```bash
GIT_SSH_COMMAND="ssh -o ProxyCommand='python3 scripts/enviar_com_taxa_limitada.py ssh.github.com 443 700000'" \
  git push ssh://git@ssh.github.com:443/jeanmira/caiualuz.git main && git fetch origin
```

## Integração contínua

Sem o gh instalado, confira pela API pública (sem dados pessoais):
`curl -s "https://api.github.com/repos/jeanmira/caiualuz/actions/runs?per_page=5"`.
