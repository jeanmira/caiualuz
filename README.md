<div align="center">

# ⚡ Caiu a Luz

**As quedas de energia do Paraná em dados públicos.**

Um mapa interativo, feito com dados oficiais da ANEEL e do INMET, para qualquer pessoa ver quantas vezes e por quanto tempo falta luz na sua cidade, e como os indicadores de cada conjunto elétrico se comparam aos limites definidos pela ANEEL.

[![Licença: PolyForm Noncommercial](https://img.shields.io/badge/licen%C3%A7a-PolyForm%20Noncommercial%201.0.0-orange)](LICENSE.md)
[![Status](https://img.shields.io/badge/status-em%20desenvolvimento-yellow)](#%EF%B8%8F-roadmap)
[![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Astro](https://img.shields.io/badge/Astro-site%20est%C3%A1tico-BC52EE?logo=astro&logoColor=white)](https://astro.build/)
[![D3](https://img.shields.io/badge/D3-mapa%20interativo-F9A03C?logo=d3dotjs&logoColor=white)](https://d3js.org/)
[![Dados abertos](https://img.shields.io/badge/dados-ANEEL%20%7C%20INMET%20%7C%20IBGE-2ea44f)](#-fontes-de-dados)

</div>

---

## 💡 Por que este projeto existe

Falta de energia é uma experiência comum para quem mora no Paraná. Os dados públicos sobre ela existem, mas estão espalhados em arquivos enormes da ANEEL e do INMET, difíceis de ler.

O **Caiu a Luz** junta esses dados, faz as contas e mostra o resultado num mapa que abre rápido no celular, com a fonte e a data de cada número.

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

Todos os números vêm de arquivos públicos e oficiais. Cada gráfico do site mostra a fonte e a data dos dados.

| Dado | Fonte | Endereço |
|------|-------|----------|
| DEC, FEC, limites e compensações | ANEEL, Indicadores coletivos de continuidade | <https://dadosabertos.aneel.gov.br/dataset/indicadores-coletivos-de-continuidade-dec-e-fec> |
| Interrupções | ANEEL, Interrupções de energia elétrica nas redes de distribuição | <https://dadosabertos.aneel.gov.br/dataset/interrupcoes-de-energia-eletrica-nas-redes-de-distribuicao> |
| Municípios de cada conjunto | ANEEL, Indicadores de qualidade por município | <https://dadosabertos.aneel.gov.br/dataset/indqual-municipio> |
| Autos de infração | ANEEL, Autos de infração | <https://dadosabertos.aneel.gov.br/dataset/auto-de-infracao> |
| Vento e chuva por hora | INMET, dados históricos das estações automáticas | <https://portal.inmet.gov.br/dadoshistoricos> |
| População | IBGE, Censo 2022, tabela 4709 | <https://sidra.ibge.gov.br/tabela/4709> |
| Malha dos municípios | IBGE, API de malhas | <https://servicodados.ibge.gov.br/api/docs/malhas?versao=4> |
| Contorno dos conjuntos elétricos | ANEEL, Base de Dados Geográfica da Distribuidora (BDGD) | <https://dadosabertos-aneel.opendata.arcgis.com/> |

Os dados da ANEEL são publicados sob a licença Open Database License (ODbL). O
projeto não usa mapas de falta de energia em tempo real nem faz coleta contínua:
só baixa os arquivos consolidados, uma vez por semana.

Os nomes dos arquivos e das colunas usados estão em [PLAN.md](PLAN.md).

## 🔬 Metodologia

A análise é **descritiva**: mostra o que os dados oficiais registram. O site não afirma o que causou as interrupções nem atribui culpa a ninguém.

- **Distribuidoras.** Todas as que têm concessão no Paraná
  (`config/projeto.toml`). De cada uma entram só os conjuntos elétricos que a
  ANEEL liga a algum município paranaense.
- **Conjuntos e municípios.** A ANEEL apura a continuidade por conjunto
  elétrico, e não por município. Cada município usa os conjuntos com mais
  interrupções registradas nele, do maior para o menor, até somarem 80% das
  interrupções do município (os arquivos informam o município desde 2026). Os
  números são do conjunto inteiro, incluindo a parte em municípios vizinhos.
- **DEC e FEC anuais.** Soma dos valores mensais publicados. Ano com menos de 12
  meses é marcado como incompleto e fica fora do ranking.
- **Ranking.** DEC apurado dividido pelo limite do mesmo ano, no último ano
  completo.
- **Interrupções.** Contam as de 3 minutos ou mais, no dia em que começaram,
  incluindo as programadas e as que a regulação exclui do DEC e do FEC. O tempo
  de restabelecimento é a mediana da duração das não programadas.
- **Clima.** Estações automáticas do INMET, com as horas convertidas de UTC para
  o horário de Brasília. Em cada dia vale a estação mais próxima do município
  que tenha medido ao menos 18 horas (até 3 estações, a até 100 km). Dia de
  clima severo: rajada de 60 km/h ou mais, ou chuva de 50 mm ou mais. Dia em que
  nenhuma estação mediu fica "sem dado meteorológico", fora das duas categorias.
  Os limiares são escolhas do projeto e ficam em `config/projeto.toml`; a
  análise de sensibilidade refaz a conta com 30, 40 e 50 mm e 50, 60 e 70 km/h.
- **Mapa.** Seis faixas de cor com aproximadamente o mesmo número de municípios,
  iguais em todos os anos. A camada por conjunto elétrico usa o contorno da
  BDGD.
- **Compensações.** Soma de todos os tipos publicados (mês, trimestre, ano, dia
  crítico e situação de emergência), conforme a lista de siglas da ANEEL.

A página "Metodologia e fontes" do site traz a mesma explicação para o leitor.

Os dois limiares de clima severo foram testados com outros valores (chuva de 30, 40 e 50 mm; rajada de 50, 60 e 70 km/h). A tabela com as nove combinações está na página de metodologia do site.

Para rodar o pipeline e conferir os números na sua máquina, veja o [guia de desenvolvimento](docs/DESENVOLVIMENTO.md).

## 🚧 Limitações

- Indicadores são médias por conjunto; uma rua ou um bairro pode ter situação
  bem diferente.
- A estação meteorológica pode ficar a dezenas de quilômetros do município, e
  as estações têm períodos sem medição. A página de cada município mostra as
  estações usadas e a distância.
- O mapa por município é uma aproximação: municípios que dividem os mesmos
  conjuntos aparecem com valores iguais.
- Os limiares de clima severo não são uma definição oficial.
- Os arquivos de interrupções anteriores a 2026 não informam o município; por
  isso a análise é feita por conjunto, e a ligação entre município e conjunto
  usa só as interrupções de 2026 em diante.
- Os dados do ano corrente são parciais e podem ser revisados.
- Alguns registros de interrupção têm duração de semanas ou meses e são
  mantidos como publicados.
- A licença de uso dos dados históricos do INMET não está explícita no portal e
  precisa ser confirmada antes da publicação.
- Os números são calculados por um programa a partir dos arquivos publicados e podem conter erros. Em caso de divergência, vale a fonte original.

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

**Código e dados têm licenças diferentes:**

| O quê | Licença |
|---|---|
| Código deste repositório | [PolyForm Noncommercial 1.0.0](LICENSE.md): uso não comercial livre; uso comercial do código exige licença paga |
| Dados derivados da ANEEL (`data/processed/` e os arquivos de dados servidos pelo site) | [ODbL 1.0](LICENSE-DATA.md): uso livre, **inclusive comercial**, com crédito à fonte e mantendo a mesma licença em bases derivadas |

Páginas, mapas, gráficos e relatórios são obras produzidas com esses dados e trazem o aviso: "Contém dados da ANEEL, disponibilizados sob a licença ODbL 1.0."

Os conjuntos de dados da ANEEL usados estão sob a ODbL no portal da agência. A BDGD da ANEEL, o INMET e o IBGE não declaram licença e são usados com crédito à fonte, pela regra geral de livre utilização dos dados do Poder Executivo federal (Decreto nº 8.777/2016, arts. 3º, IV, e 4º). O INMET informa que "o uso e aplicação desses dados é de responsabilidade do usuário" ([fonte](https://portal.inmet.gov.br/noticias/saiba-como-acessar-os-dados-meteorol%C3%B3gicos-dispon%C3%ADveis-no-site-do-inmet)). Detalhes em [LICENSE-DATA.md](LICENSE-DATA.md).

## ⚠️ Aviso legal

- **Independente e não oficial.** Projeto de uma pessoa física, sem vínculo com a ANEEL, o INMET, o IBGE nem com qualquer distribuidora de energia ou empresa do seu grupo.
- **Uso nominativo das marcas.** Os nomes das distribuidoras aparecem só para identificar a quem os dados oficiais se referem, sem logotipos, cores ou qualquer conotação comercial. Cada distribuidora é identificada pelo CNPJ que consta nos arquivos da ANEEL.
- **Conteúdo descritivo.** O site mostra o que os dados públicos registram. Não afirma a causa de nenhuma interrupção nem a responsabilidade de ninguém, e não é laudo técnico, perícia, parecer jurídico nem documento oficial.
- **Erros e correções.** Os números são calculados por um programa e podem conter erros; em caso de divergência, vale a fonte original. Pedidos de correção e manifestações de empresas e órgãos citados vão por [issue](https://github.com/jeanmira/caiualuz/issues), com primeira resposta em até 10 dias úteis; as correções ficam registradas com data na página "Correções e manifestações" do site.
- **Privacidade.** O site não coleta dados pessoais: não há cadastro, cookies, rastreadores nem recursos de terceiros.

## 👤 Autor

**Jean Marcelo Mira Junior**, engenheiro mecatrônico, trabalha com testes automatizados e IA.

[![GitHub](https://img.shields.io/badge/GitHub-jeanmira-181717?logo=github)](https://github.com/jeanmira)

<div align="center">

Se o projeto te ajudou, deixe uma ⭐ no repositório.

</div>
