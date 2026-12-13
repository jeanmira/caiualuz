"""Pipeline de dados sobre interrupções de energia elétrica.

O pacote é dividido em etapas, na ordem em que os dados percorrem o pipeline:

- ``download``: busca os arquivos públicos (ANEEL, INMET, IBGE);
- ``limpeza``: corrige tipos, remove duplicatas e unifica formatos;
- ``juncao``: cruza interrupções com o clima de cada dia;
- ``metricas``: calcula as tabelas pequenas que o site exibe.
"""
