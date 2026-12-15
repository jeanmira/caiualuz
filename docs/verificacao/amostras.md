# Amostras conferidas contra os arquivos brutos

Gerado por `python -m verificacao` (módulo `verificacao/amostras.py`). Semente fixa: `20261214` (`random.Random(semente).sample`).

## 30 interrupções

População: as interrupções do recorte que entram nas contagens publicadas (3 minutos ou mais, distribuidoras e conjuntos do recorte, linhas inteiramente iguais contadas uma vez), ordenadas por arquivo, conjunto, início, fim e identificador. Cada sorteada foi procurada no Parquet original com `pyarrow` (sem DuckDB), pelo identificador, e conferida em conjunto, início, fim e, a partir de 2026, município. Início e fim estão no horário local, como a ANEEL publica (o Parquet não traz fuso; o perfil das horas abaixo confirma). Até 2025 o arquivo não traz município: a coluna mostra quantos municípios do Paraná a ligação da ANEEL associa ao conjunto. *Páginas que contam*: páginas de município cujos conjuntos principais ou antecessores incluem o da interrupção (a contagem de cada página soma os conjuntos inteiros); vazio quando o conjunto não é principal nem antecessor de nenhuma página. Essas interrupções entram no total do estado, mas em nenhuma página (ver linhagem.md). *Confere*: a linha existe no Parquet original com o mesmo identificador, conjunto, início, fim e município.

| # | Arquivo | Identificador | Conjunto | Município | Início (local) | Fim (local) | Duração (min) | Programada | Linhas no bruto | Páginas que contam | Confere |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 2020 | `2042774238-14637` | 14637 | (2 no PR) | 2020-10-04 20:04:58 | 2020-10-04 21:42:00 | 97.03 | não | 1 | Coronel Domingos Soares, Palmas | sim |
| 2 | 2020 | `2001822851-2001822871-14652` | 14652 | (7 no PR) | 2020-06-04 10:24:00 | 2020-06-04 19:21:00 | 537.0 | não | 1 | Antônio Olinto, Campo do Tenente, Lapa ... | sim |
| 3 | 2020 | `2042722549-14658` | 14658 | (17 no PR) | 2020-05-24 04:33:50 | 2020-05-24 11:45:00 | 431.17 | não | 1 | Ampére, Barracão, Bom Jesus do Sul ... | sim |
| 4 | 2020 | `2001812569-15567` | 15567 | (1 no PR) | 2020-04-26 11:27:39 | 2020-04-26 13:31:00 | 123.35 | não | 1 | Campo Magro, Curitiba | sim |
| 5 | 2020 | `1011463139-15574` | 15574 | (6 no PR) | 2020-05-23 08:09:14 | 2020-05-23 10:10:00 | 120.77 | não | 1 | Carambeí, Ponta Grossa, Tibagi | sim |
| 6 | 2020 | `2001798375-15920` | 15920 | (1 no PR) | 2020-02-27 06:11:10 | 2020-02-27 08:37:00 | 145.83 | não | 1 |  | sim |
| 7 | 2020 | `1021698577-15934` | 15934 | (11 no PR) | 2020-05-13 09:58:03 | 2020-05-13 11:25:00 | 86.95 | não | 1 | Bom Sucesso, Cambira, Jandaia do Sul ... | sim |
| 8 | 2020 | `2001808222-15950` | 15950 | (6 no PR) | 2020-04-06 19:14:00 | 2020-04-06 19:27:00 | 13.0 | não | 1 | Adrianópolis, Cerro Azul, Tunas do Paraná ... | sim |
| 9 | 2021 | `1455652` | 12640 | (1 no PR) | 2021-08-02 13:55:00 | 2021-08-02 16:25:00 | 150.0 | não | 1 | Campo Largo | sim |
| 10 | 2021 | `2042842317-14602` | 14602 | (15 no PR) | 2021-02-17 15:21:12 | 2021-02-17 16:26:00 | 64.8 | não | 1 | Altamira do Paraná, Anahy, Cafelândia ... | sim |
| 11 | 2021 | `1021773946-14623` | 14623 | (5 no PR) | 2021-03-05 11:50:18 | 2021-03-05 12:28:00 | 37.7 | não | 1 | Conselheiro Mairinck, Guapirama, Jundiaí do Sul ... | sim |
| 12 | 2021 | `1011532421-15565` | 15565 | (16 no PR) | 2021-01-25 09:16:18 | 2021-01-25 12:12:00 | 175.7 | não | 1 | Fernandes Pinheiro, Inácio Martins, Irati ... | sim |
| 13 | 2021 | `2031847525-15572` | 15572 | (8 no PR) | 2021-03-25 13:17:00 | 2021-03-25 15:15:00 | 118.0 | sim | 1 | Icaraíma, Umuarama, Alto Paraíso ... | sim |
| 14 | 2021 | `1021773340-15931` | 15931 | (16 no PR) | 2021-03-03 10:15:00 | 2021-03-03 15:35:00 | 320.0 | sim | 1 | Carlópolis, Joaquim Távora, Quatiguá ... | sim |
| 15 | 2022 | `2031995566-14651` | 14651 | (15 no PR) | 2022-09-13 08:14:00 | 2022-09-13 13:59:00 | 345.0 | não | 1 | Amaporã, Diamante do Norte, Itaúna do Sul ... | sim |
| 16 | 2022 | `1011637319-15959` | 15959 | (9 no PR) | 2022-03-15 19:52:00 | 2022-03-16 16:08:00 | 1216.0 | não | 1 | Bituruna, Cruz Machado, General Carneiro ... | sim |
| 17 | 2022 | `2002114947-15970` | 15970 | (8 no PR) | 2022-10-17 14:51:00 | 2022-10-17 17:00:00 | 129.0 | não | 1 | Almirante Tamandaré, Cerro Azul, Itaperuçu ... | sim |
| 18 | 2023 | `1011742331-1011742353-14632` | 14632 | (15 no PR) | 2023-03-22 18:35:00 | 2023-03-23 14:30:00 | 1195.0 | não | 1 | Boa Ventura de São Roque, Campina do Simão, Cândido de Abreu ... | sim |
| 19 | 2023 | `2043268284-15928` | 15928 | (13 no PR) | 2023-09-10 07:18:00 | 2023-09-10 09:06:00 | 108.0 | não | 1 | Ouro Verde do Oeste, São José das Palmeiras, São Pedro do Iguaçu ... | sim |
| 20 | 2024 | `2032227055-15571` | 15571 | (19 no PR) | 2024-09-06 06:37:00 | 2024-09-06 08:58:00 | 141.0 | não | 1 | Alto Piquiri, Cafezal do Sul, Cruzeiro do Oeste ... | sim |
| 21 | 2024 | `1011929878-15958` | 15958 | (14 no PR) | 2024-12-30 09:29:00 | 2024-12-30 13:56:00 | 267.0 | não | 1 | Imbaú, Ortigueira, Reserva ... | sim |
| 22 | 2024 | `2002432245-2002432469-15970` | 15970 | (8 no PR) | 2024-12-10 09:40:00 | 2024-12-11 02:45:00 | 1025.0 | não | 1 | Almirante Tamandaré, Cerro Azul, Itaperuçu ... | sim |
| 23 | 2024 | `1022098620-16780` | 16780 | (18 no PR) | 2024-06-28 19:06:00 | 2024-06-28 20:33:00 | 87.0 | não | 1 | Arapoti, Carlópolis, Joaquim Távora ... | sim |
| 24 | 2025 | `1022166010-14662` | 14662 | (13 no PR) | 2025-02-14 18:07:00 | 2025-02-14 20:50:00 | 163.0 | não | 2 | Borrazópolis, Califórnia, Cruzmaltina ... | sim |
| 25 | 2025 | `2503599660360020-755145849-14665` | 14665 | (12 no PR) | 2025-12-12 16:14:00 | 2025-12-13 03:07:00 | 653.0 | não | 2 | Congonhinhas, Cornélio Procópio, Leópolis ... | sim |
| 26 | 2025 | `2002533814-740506078-15924` | 15924 | (9 no PR) | 2025-07-31 09:23:00 | 2025-07-31 10:41:00 | 78.0 | não | 2 | Araucária, Contenda | sim |
| 27 | 2025 | `2043645764-751635597-16760` | 16760 | (16 no PR) | 2025-09-20 17:29:00 | 2025-09-20 18:17:00 | 48.0 | não | 2 | Braganey, Cafelândia, Corbélia ... | sim |
| 28 | 2026 | `2043757710-4122156-727701076-14642` | 14642 | 4122156 | 2026-03-20 12:23:00 | 2026-03-20 17:25:00 | 302.0 | não | 1 | Candói, Cantagalo, Goioxim ... | sim |
| 29 | 2026 | `261231741412317421` | 15928 | 4117453 | 2026-09-19 21:35:00 | 2026-09-19 23:06:00 | 91.0 | não | 1 | Ouro Verde do Oeste, São José das Palmeiras, São Pedro do Iguaçu ... | sim |
| 30 | 2026 | `261232036912321027_2` | 16768 | 4109757 | 2026-09-20 10:08:02 | 2026-09-20 11:04:54 | 56.87 | não | 1 | Braganey, Campo Bonito, Cascavel ... | sim |

## 10 dias do INMET

População: os dias com chuva e rajada publicados nas páginas (lista dos dias com mais interrupções), 804 pares estação e dia distintos. Pares com valores diferentes entre páginas: 0. Cada dia sorteado foi refeito com o módulo `csv` direto do ZIP anual do INMET. A linha das H UTC vale de H-1 a H UTC e o dia é o do início dessa hora no horário de Brasília (UTC-3 desde o fim do horário de verão, em 2019): o dia local D reúne as linhas das 04h UTC de D às 03h UTC de D+1. Critério: chuva igual a 0,05 mm e rajada a 0,01 km/h (a chuva publicada tem uma casa e a rajada vem de m/s vezes 3,6).

| # | Estação | Dia (local) | Janela lida (UTC) | Página | Chuva publicada (mm) | Chuva no ZIP (mm) | Rajada publicada (km/h) | Rajada no ZIP (km/h) | Horas com chuva e rajada | Tipo publicado | Confere |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | A716 | 2024-09-21 | 2024-09-21 04h a 2024-09-22 03h | Andirá | 0.0 | 0.0 | 31.32 | 31.32 | 24 | `tempo_bom` | sim |
| 2 | A746 | 2024-12-31 | 2024-12-31 04h a 2025-01-01 03h | Pontal do Paraná | 12.4 | 12.4 | 17.64 | 17.64 | 24 | `tempo_bom` | sim |
| 3 | A752 | 2021-10-24 | 2021-10-24 04h a 2021-10-25 03h | Xambrê | 3.8 | 3.8 | 33.48 | 33.48 | 15 | `sem_dado_meteorologico` | sim |
| 4 | A807 | 2020-06-30 | 2020-06-30 04h a 2020-07-01 03h | Araucária | 14.0 | 14.0 | 96.12 | 96.12 | 24 | `clima_severo` | sim |
| 5 | A818 | 2024-09-20 | 2024-09-20 04h a 2024-09-21 03h | Guamiranga | 31.8 | 31.8 | 77.04 | 77.04 | 24 | `clima_severo` | sim |
| 6 | A821 | 2021-11-08 | 2021-11-08 04h a 2021-11-09 03h | Conselheiro Mairinck | 8.8 | 8.8 | 75.6 | 75.6 | 14 | `clima_severo` | sim |
| 7 | A825 | 2022-10-31 | 2022-10-31 04h a 2022-11-01 03h | Nova Olímpia | 38.2 | 38.2 | 51.12 | 51.12 | 24 | `tempo_bom` | sim |
| 8 | A835 | 2020-04-06 | 2020-04-06 04h a 2020-04-07 03h | Bom Sucesso |  |  | 60.84 | 60.84 | 0 | `clima_severo` | sim |
| 9 | A835 | 2023-10-09 | 2023-10-09 04h a 2023-10-10 03h | Mandaguaçu | 0.0 | 0.0 | 24.48 | 24.48 | 24 | `tempo_bom` | sim |
| 10 | A876 | 2024-09-13 | 2024-09-13 04h a 2024-09-14 03h | Clevelândia | 0.4 | 0.4 | 103.68 | 103.68 | 24 | `clima_severo` | sim |

## Fusos horários

Se a ANEEL publicasse em UTC, o pico das interrupções programadas (marcadas em horário comercial) cairia por volta das 11h-13h. Se o INMET publicasse em horário local, a temperatura máxima cairia por volta das 14h-16h no arquivo; em UTC ela cai às 17h-19h.

### ANEEL (2020 a 2025)

| Hora local de início | Programadas | Não programadas |
|---|---|---|
| 0 | 41 | 29675 |
| 1 | 40 | 24064 |
| 2 | 22 | 20573 |
| 3 | 12 | 20773 |
| 4 | 10 | 22049 |
| 5 | 42 | 41815 |
| 6 | 219 | 87741 |
| 7 | 1772 | 138488 |
| 8 | 16019 | 185590 |
| 9 | 47728 | 188147 |
| 10 | 44639 | 177933 |
| 11 | 9252 | 159749 |
| 12 | 5297 | 140932 |
| 13 | 29006 | 159067 |
| 14 | 18662 | 174681 |
| 15 | 5400 | 181500 |
| 16 | 1917 | 186519 |
| 17 | 965 | 186020 |
| 18 | 519 | 187028 |
| 19 | 208 | 153825 |
| 20 | 87 | 106488 |
| 21 | 38 | 78696 |
| 22 | 48 | 57443 |
| 23 | 42 | 41150 |

### INMET (estações do Paraná)

| Hora UTC da máxima | Dias |
|---|---|
| 0 | 7113 |
| 1 | 1069 |
| 2 | 516 |
| 3 | 289 |
| 4 | 193 |
| 5 | 151 |
| 6 | 118 |
| 7 | 96 |
| 8 | 76 |
| 9 | 60 |
| 10 | 71 |
| 11 | 196 |
| 12 | 651 |
| 13 | 2064 |
| 14 | 5327 |
| 15 | 11863 |
| 16 | 23608 |
| 17 | 44747 |
| 18 | 61445 |
| 19 | 40674 |
| 20 | 8908 |
| 21 | 646 |
| 22 | 91 |
| 23 | 180 |
