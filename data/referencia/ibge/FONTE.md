# Arquivos do IBGE

Cópia local usada pelo pipeline no lugar do download. Só o estado analisado.
Gerado por `python -m caiualuz atualizar-ibge`, que baixa os arquivos de novo e
reescreve esta página.

- **Data do download:** 13/12/2026
- **Conteúdo:** o JSON devolvido pelo serviço de dados do IBGE, regravado sem
  mudança nos valores.

| Arquivo | Origem | SHA-256 |
|---|---|---|
| `malha_dos_municipios.geojson` | <https://servicodados.ibge.gov.br/api/v4/malhas/estados/41?formato=application/vnd.geo+json&qualidade=minima&intrarregiao=municipio> | `655bad3fa9e0c028214ac3dfbfd6f25617a0ee22f02e765f9b4cf4a3a19ddcc6` |
| `malha_dos_municipios.topojson` | <https://servicodados.ibge.gov.br/api/v4/malhas/estados/41?formato=application/json&qualidade=minima&intrarregiao=municipio> | `1fe7434f8fe070322de0ce4b8b68ba3e8f694830c12f621616a04fa739445e17` |
| `populacao_censo_2022.json` | <https://servicodados.ibge.gov.br/api/v3/agregados/4709/periodos/2022/variaveis/93?localidades=N6%5BN3%5B41%5D%5D> | `44cc7700914b2dbda32875fc4f94db25f23ef6cccd843afb5583ddb96d0b5e51` |

`populacao_censo_2022.json` traz também a lista, os nomes e os códigos dos
municípios.

## Crédito

> Fonte: IBGE, Instituto Brasileiro de Geografia e Estatística. Malha Municipal
> Digital e Censo Demográfico 2022 (tabela 4709).

- **Malha:** o IBGE publica a Malha Municipal Digital e os produtos derivados dela
  "sob licença compatível com 'Creative Commons BY 4.0'"
  (<https://creativecommons.org/licenses/by/4.0/>), com atribuição dos créditos.
  Está na página 10 de
  [Malha Municipal Digital e Áreas Territoriais 2024](https://biblioteca.ibge.gov.br/visualizacao/livros/liv102169.pdf),
  consultada em 15/12/2026. O IBGE informa no mesmo documento que não responde por
  efeitos do uso dos dados.
- **População:** dados públicos do Censo Demográfico 2022
  (<https://sidra.ibge.gov.br/tabela/4709>), usados com crédito à fonte.
