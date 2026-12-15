# Acessibilidade das cores

Gerado por `node site/scripts/relatorio_de_cores.ts` (rode de novo depois de
mudar qualquer cor). Contraste pela fórmula da WCAG 2.2; daltonismo pelas
matrizes de Machado, Oliveira e Fernandes (2009) com severidade máxima;
distância perceptual no espaço OKLab.

A faixa mais escura do mapa fica a 1,6:1 do fundo escuro, abaixo de 3:1. Por
isso cada município tem contorno claro, o valor aparece na dica, no rótulo para
leitor de tela e na tabela abaixo do mapa, e nenhuma informação depende só da
cor (WCAG 1.4.1 e 1.4.11).

## Contraste de texto (WCAG 2.2, nível AA: 4,5)

| Fundo | Texto | Contraste |
|---|---|---|
| leitura claro | texto principal (#1c1a17) | 15.68 passa |
| leitura claro | texto secundário (#575148) | 7.09 passa |
| leitura claro | links (#6a176e) | 9.67 passa |
| leitura escuro | texto principal (#f1ebdf) | 15.60 passa |
| leitura escuro | texto secundário (#bdb4a6) | 9.03 passa |
| leitura escuro | links (#f8cd37) | 12.15 passa |
| noite (página inicial) | texto principal (#f1ebdf) | 17.40 passa |
| noite (página inicial) | texto secundário (#bdb4a6) | 10.08 passa |
| noite (página inicial) | links e acento (luz) (#f8cd37) | 13.55 passa |
| noite (página inicial) | títulos e números (luz) (#f8fb9a) | 18.94 passa |

## Contraste das séries dos gráficos (WCAG 1.4.11: 3)

| Fundo | Série | Contraste |
|---|---|---|
| leitura claro | série 1 (#6a176e) | 9.67 passa |
| leitura claro | série 2 (#dd513a) | 3.57 passa |
| leitura escuro | série 1 (#f8cd37) | 12.15 passa |
| leitura escuro | série 2 (#cc4248) | 3.91 passa |

## Escala do mapa (#520e6d, #8f2469, #c83f4b, #f1711f, #fcb418, #f5f992) sobre #02020c

| Visão | Ordem das faixas mantida | Menor distância entre vizinhas (OKLab ×100) | Contraste da faixa mais próxima do fundo |
|---|---|---|---|
| normal | sim | 14.5 | 1.62 |
| protanopia | sim | 8.9 | 1.61 |
| deuteranopia | sim | 12.5 | 1.68 |
| tritanopia | sim | 10.9 | 1.67 |
| cinza | sim | 11.4 | 1.61 |
