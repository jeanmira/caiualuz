# 0009. Cobertura mínima das estações em cada ano

**Contexto.** Um dia com poucas horas medidas só é classificado quando já
registrou chuva ou vento acima do limiar. Num ano em que a estação quase não
mediu, sobravam quase só dias severos: em 2022, oito municípios apareciam no
mapa com 0% de quedas em tempo bom, com 2 a 8 dias classificados no ano. A
estação A822, por outro lado, registrou rajada zero em todos os dias medidos de
2020, e eles passavam por tempo bom.

**Decisão.**

- Um ano só entra nas métricas que dependem do tempo, em cada lugar, se as
  estações dele mediram o mínimo de horas em ao menos 50% dos dias
  considerados (sem os dias dos meses que faltam no arquivo da ANEEL).
- Abaixo disso o ano sai inteiro: percentual em tempo bom, médias por dia,
  razão, sensibilidade e tabela por ano. O site mostra "sem dado" e o motivo. As
  contagens de interrupções não mudam.
- Dia com rajada máxima zero é anemômetro parado: conta como sem medição de
  vento. A chuva do dia continua valendo.
- A razão que compara cada conjunto com ele mesmo passa a valer também nas
  páginas com mais de um conjunto.

**Sensibilidade, no estado, de 2020 a 2025.**

| Cobertura mínima | Pares de município e ano | Pares de conjunto e ano | Razão, cada conjunto com ele mesmo | Começaram em tempo bom |
|---|---:|---:|---:|---:|
| sem exigência | 2.394 | 998 | 3,09 | 88,3% |
| 50% (em uso) | 2.149 | 926 | 3,12 | 88,4% |
| 70% | 2.027 | 886 | 3,11 | 88,7% |
| 80% | 1.978 | 868 | 3,11 | 88,6% |

**Consequências.** A conclusão do estado não muda com o corte. Saem 245 pares de
município e ano até 2025 e 77 em 2026; nenhuma página fica sem nenhum ano. Um
teste impede que um par abaixo do corte apareça com número.
