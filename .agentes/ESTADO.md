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
