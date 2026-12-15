"""Segunda implementação dos números publicados pelo site, com código separado do pipeline.

O pacote lê os arquivos brutos de ``data/raw`` com consultas próprias em DuckDB,
refaz as contas a partir das regras declaradas na metodologia e compara o
resultado com ``data/processed``. Nenhuma função de ``caiualuz`` é importada:
um erro de lógica no pipeline só aparece se a conta for refeita por outro
caminho.

A verificação confere a implementação, não o método: as definições (limiares,
recorte, escolha das estações, razões) são as mesmas do pipeline, salvo o centro
do município (``geografia.py``), e uma definição ruim passaria pelos dois lados.

Uso local (precisa dos arquivos brutos): ``python -m verificacao``.
"""
