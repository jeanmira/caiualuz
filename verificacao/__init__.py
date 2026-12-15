"""Segunda implementação, independente do pipeline, dos números publicados pelo site.

O pacote lê os arquivos brutos de ``data/raw`` com consultas próprias em DuckDB,
refaz as contas a partir das regras declaradas na metodologia e compara o
resultado com ``data/processed``. Nenhuma função de ``caiualuz`` é importada:
um erro de lógica no pipeline só aparece se a conta for refeita por outro
caminho.

Uso local (precisa dos arquivos brutos): ``python -m verificacao``.
"""
