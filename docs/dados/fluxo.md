# Fluxo dos dados

Do arquivo público ao JSON que o site lê. As tabelas estão no [modelo](modelo.md)
e no [dicionário](dicionario.md).

```mermaid
flowchart TD
    subgraph fontes[Fontes públicas]
        ANEEL["ANEEL<br/>interrupções, DEC e FEC, limites,<br/>ligação conjunto-município, autos"]
        INMET["INMET<br/>chuva e rajada por hora"]
        IBGE["IBGE<br/>malha e população"]
    end

    ANEEL -->|download| BRUTO
    INMET -->|download| BRUTO
    IBGE -->|cópia no repositório| REF["data/referencia/ibge<br/>com SHA-256"]
    BRUTO["Bruto<br/>data/raw"]

    BRUTO --> VB{{"Pandera<br/>colunas obrigatórias"}}
    VB --> LIMPO["Limpo<br/>dois formatos de interrupção em um,<br/>tipos, duplicatas, UTC para horário local"]
    LIMPO --> VL{{"Pandera<br/>tipos, faixas, chaves,<br/>regras entre colunas"}}
    VL --> AGREGADO["Agregado<br/>conjuntos do município, dias classificados,<br/>indicadores anuais, contagens"]
    REF --> AGREGADO
    AGREGADO --> VA{{"Pandera<br/>indicadores anuais, ranking,<br/>parcelas, dias"}}
    VA --> JSON["JSON do site<br/>data/processed"]
    JSON --> SITE["Site estático<br/>Astro e D3"]

    BRUTO --> DUCK["Recálculo independente<br/>SQL no DuckDB, sem código do pipeline"]
    REF --> DUCK
    DUCK --> COMPARA{"Comparação<br/>valor a valor"}
    JSON --> COMPARA
    COMPARA -->|0 divergências| OK["docs/verificacao"]
    COMPARA -->|alguma diferença| FALHA["O teste falha"]
```

Uma tabela que não segue o esquema para o processamento, com a lista das regras
violadas. Nada é publicado pela metade.

## Regras das junções

| Junção | Regra |
|---|---|
| Interrupção → conjunto | Pelo código do conjunto, que toda interrupção traz; entram só os conjuntos que a ANEEL liga a algum município do estado. |
| Conjunto → município | Cada município usa os conjuntos com mais interrupções registradas nele desde 2026, do maior para o menor, até somarem 80%. |
| Conjunto extinto → município | Se todos os conjuntos atuais do município começaram depois, os anos anteriores vêm dos extintos que a ANEEL ainda liga a ele e que terminaram antes. |
| Município → estação | As até 3 estações mais próximas do centro do município, a até 100 km; a mais próxima entra a qualquer distância. |
| Estação → dia | Em cada dia vale a estação mais próxima que mediu chuva e rajada em ao menos 18 horas, ou que, mesmo com menos horas, registrou valor acima do limiar. |
| Medição horária → dia local | A linha das H UTC vale para a hora que termina em H; o dia é o do começo dessa hora no horário de Brasília. |
| Dia → tipo de tempo | Severo com 50 mm de chuva ou mais, ou rajada de 60 km/h ou mais; sem dado se nenhuma estação mediu o suficiente; tempo bom nos demais. |
| Interrupção → tipo de tempo | Pelo dia local em que a interrupção começou, mesmo que ela termine no dia seguinte. |
| Ano → comparação com o clima | Um ano só entra se as estações mediram ao menos 50% dos dias considerados; meses que faltam no arquivo da distribuidora saem da conta. |
| DEC e FEC → limite | Pelo conjunto e pelo ano: soma dos meses publicados dividida pelo limite do mesmo ano. |

Os valores de 80%, 3 estações, 100 km, 18 horas, 50 mm, 60 km/h e 50% ficam em
[`config/projeto.toml`](../../config/projeto.toml). A hora de cada medição é uma
suposição declarada: o INMET informa que os horários estão em UTC, mas não diz se
a linha vale para a hora que começa ou para a que termina. As evidências estão no
[relatório da verificação](../verificacao/relatorio-verificacao.md).

## Como adaptar para outro estado

O projeto foi feito e conferido só para o Paraná. A maior parte das escolhas está
na configuração, mas **há partes do código e do site que precisam de ajuste**, e os
números de outro estado precisam passar pela mesma verificação antes de qualquer
uso.

### O que é específico do Paraná

| O quê | Onde |
|---|---|
| Sigla e código do estado | `[abrangencia]` em `config/projeto.toml` |
| Distribuidoras, com sigla e CNPJ | `[[distribuidoras]]` em `config/projeto.toml` |
| Estados de onde saem as estações | `[estacoes_meteorologicas]` em `config/projeto.toml` |
| Contorno dos conjuntos, um arquivo por distribuidora | `[[bases_geograficas]]` em `config/projeto.toml` |
| Malha e população | `data/referencia/ibge` |
| Fuso horário | `FUSO_HORARIO_LOCAL` em `src/caiualuz/limpeza/clima.py`; na verificação, `clima.py`, `recorte.py` e `amostras.py` |
| Filtro do estado numa amostra da verificação | `verificacao/amostras.py` |
| Nome do estado, títulos e textos | páginas e componentes em `site/src`, e `configuracao_do_site.ts` |
| 399 municípios, Toledo e outros exemplos | testes em `tests` e `site/tests`, capturas de referência e roteiro da demonstração |
| Meses ausentes, mudança de 2022 e outras limitações | metodologia do site, README e `docs` |

### Passo a passo

1. Em `config/projeto.toml`, troque o estado, as distribuidoras, os estados das
   estações (o analisado e os vizinhos) e os identificadores da base geográfica.
2. Baixe a malha e a população do novo estado:
   `python -m caiualuz atualizar-ibge`. Confira o `FONTE.md` gerado.
3. Se o estado não segue o horário de Brasília, mude o fuso no pipeline e na
   verificação. Um estado com mais de um fuso pede mudança na regra, e não só na
   constante.
4. Baixe e processe: `python -m caiualuz baixar` e `python -m caiualuz processar`.
   Uma grafia nova de causa ou um formato diferente de alguma distribuidora para o
   processamento com uma mensagem; corrija a leitura nas duas implementações.
5. Extraia o contorno dos conjuntos: `python -m caiualuz conjuntos`.
6. Rode `python -m verificacao`. Só siga com 0 divergências.
7. Procure meses ausentes e conjuntos criados ou extintos no período. As
   limitações do Paraná não valem para outro estado, e as dele precisam ser
   escritas.
8. Troque os textos do site e do README e os exemplos dos testes, e grave novas
   capturas de referência.
9. Confira as faixas de cor do mapa e os limites de tamanho de página: um estado
   com muito mais municípios pode passar do orçamento de desempenho.
