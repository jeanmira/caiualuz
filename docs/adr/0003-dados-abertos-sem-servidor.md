# 0003. Dados abertos processados em lote, sem servidor nem banco

**Contexto.** As fontes (ANEEL, INMET, IBGE) publicam arquivos consolidados,
alguns com milhões de linhas, atualizados no máximo uma vez por semana.

**Decisão.** Um pipeline em Python (pandas e DuckDB) baixa os arquivos, limpa,
cruza e grava JSON pequenos em `data/processed`, que ficam versionados no git.
Um workflow semanal do GitHub Actions refaz tudo e registra os arquivos novos;
o site é construído a partir deles. Cada etapa tem testes com amostras dos
arquivos reais.

**Alternativas descartadas.** Consultar as fontes em tempo real (lento, frágil
e, no caso de mapas de falta de energia em tempo real, fora do escopo
escolhido). Banco de dados hospedado (custo e manutenção sem necessidade).

**Consequências.** O histórico do git mostra exatamente quando cada número
mudou. Os dados derivados da ANEEL ficam sob ODbL 1.0 (LICENSE-DATA.md). O
pipeline do estado inteiro leva cerca de 3 minutos e 3 GB de memória.
