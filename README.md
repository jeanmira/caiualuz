<div align="center">

# ⚡ Caiu a Luz

**As quedas de energia do Paraná em dados públicos.**

Um mapa interativo, feito com dados oficiais da ANEEL e do INMET, para qualquer pessoa ver quantas vezes e por quanto tempo falta luz na sua cidade, e se a distribuidora cumpre os limites da ANEEL.

[![Licença: PolyForm Noncommercial](https://img.shields.io/badge/licen%C3%A7a-PolyForm%20Noncommercial%201.0.0-orange)](LICENSE.md)
[![Status](https://img.shields.io/badge/status-em%20desenvolvimento-yellow)](#%EF%B8%8F-roadmap)
[![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Astro](https://img.shields.io/badge/Astro-site%20est%C3%A1tico-BC52EE?logo=astro&logoColor=white)](https://astro.build/)
[![D3](https://img.shields.io/badge/D3-mapa%20interativo-F9A03C?logo=d3dotjs&logoColor=white)](https://d3js.org/)
[![Dados abertos](https://img.shields.io/badge/dados-ANEEL%20%7C%20INMET%20%7C%20IBGE-2ea44f)](#-fontes-de-dados)

</div>

---

## 💡 Por que este projeto existe

Quem mora no Paraná conhece a cena: o vento aperta, a luz pisca e a casa fica no escuro. Os dados para entender isso existem, mas estão espalhados em arquivos enormes da ANEEL e do INMET, difíceis de ler.

O **Caiu a Luz** junta esses dados, faz as contas e mostra tudo num mapa que abre rápido no celular.

## 🗺️ O que o site mostra

- **Mapa do Paraná por município**, colorido pelo indicador que você escolher.
- **Limites da ANEEL**: os indicadores de continuidade (DEC e FEC) de cada conjunto elétrico comparados à meta.
- **Clima severo x tempo bom**: quedas em dias de vendaval ou chuva forte separadas das quedas em dias de tempo bom, cruzando com as estações do INMET.
- **Tempo de restabelecimento**: quanto tempo a energia leva para voltar.
- **Mapa por conjunto elétrico**: uma segunda camada com DEC e FEC como percentual do limite.
- **Ranking** dos conjuntos elétricos das cinco distribuidoras com concessão no estado.
- **Seus direitos**: o caminho para reclamar na distribuidora, na ouvidoria e na ANEEL, com links oficiais.

## ✨ Experiência

- Toque num município e o mapa aproxima com uma transição suave.
- Painel com o resumo da cidade e a série histórica.
- Linha do tempo com play, animando o mapa ano a ano.
- Busca de município com autocompletar.
- Leve no 4G: o mapa chega pronto do servidor e funciona até sem JavaScript.
- Acessível por teclado e leitor de tela, com tema claro e escuro.

## 🏗️ Como funciona

```mermaid
flowchart LR
    A[ANEEL<br/>interrupções, DEC e FEC] --> P[Pipeline em Python]
    B[INMET<br/>vento e chuva] --> P
    C[IBGE<br/>malha dos municípios] --> P
    P --> J[Dados processados<br/>JSON]
    J --> S[Site estático<br/>Astro + D3]
    G[GitHub Actions<br/>toda semana] -.atualiza.-> P
    S --> W[Hospedagem estática]
```

Os dados são baixados e recalculados automaticamente toda semana. Não há servidor rodando nem coleta de dados pessoais.

## 📊 Fontes de dados

| Fonte | O que usamos |
| --- | --- |
| [ANEEL, dados abertos](https://dadosabertos.aneel.gov.br/) | Interrupções, indicadores DEC e FEC, limites, compensações e autos de infração |
| [INMET](https://portal.inmet.gov.br/) | Vento, rajada e chuva das estações automáticas |
| [IBGE](https://servicodados.ibge.gov.br/api/docs/malhas?versao=4) | Malha e códigos dos municípios |

Cada gráfico do site mostra a fonte e a data da última atualização.

## 🔬 Metodologia e limitações

- A análise é **descritiva**: mostra o que os dados registram, sem afirmar causas.
- Os limites da ANEEL valem por **conjunto elétrico**, que pode cobrir mais de um município.
- A estação do INMET mais próxima pode ficar a dezenas de quilômetros e ter dias sem medição. Nesses dias vale a estação seguinte; se nenhuma mediu, o dia fica fora da comparação.
- Os dados da ANEEL são publicados com alguns meses de atraso.

A metodologia completa fica numa página própria do site. Para rodar o pipeline e o site na sua máquina, veja o [guia de desenvolvimento](docs/DESENVOLVIMENTO.md).

## 🧰 Tecnologias

**Dados:** Python, pandas · **Site:** Astro, D3 (d3-geo, d3-zoom), TopoJSON · **Automação:** GitHub Actions · **Qualidade:** pytest, ruff, bandit

## 🛣️ Roadmap

- [x] Pipeline de dados da ANEEL, INMET e IBGE
- [x] Análises de Toledo (PR)
- [x] Site estático com gráficos leves
- [x] Todos os municípios do Paraná, com as cinco distribuidoras do estado
- [x] Mapa interativo com D3
- [ ] Publicação do site
- [ ] Comparação antes e depois de 2023
- [ ] Relatórios em PDF por município

## ⚖️ Licença e uso comercial

O código está sob a **[PolyForm Noncommercial License 1.0.0](LICENSE.md)**.

- ✅ **Livre** para uso pessoal, estudo, pesquisa, ensino, imprensa e organizações sem fins lucrativos.
- 💼 **Uso comercial** exige uma licença comercial paga. Fale comigo pelo [GitHub](https://github.com/jeanmira).

Os dados em si pertencem às suas fontes oficiais e seguem as condições de cada uma.

## ⚠️ Aviso

Este é um projeto **independente e não oficial**. Não tem vínculo com a ANEEL, o INMET, o IBGE nem com qualquer distribuidora de energia.

## 👤 Autor

**Jean Marcelo Mira Junior**, engenheiro mecatrônico, trabalha com testes automatizados e IA.

[![GitHub](https://img.shields.io/badge/GitHub-jeanmira-181717?logo=github)](https://github.com/jeanmira)

<div align="center">

Se o projeto te ajudou, deixe uma ⭐ no repositório.

</div>
