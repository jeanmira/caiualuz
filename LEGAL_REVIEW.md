# Revisão jurídica do projeto

13/12/2026. Revisão do conteúdo público do site, do README, dos dados e das
mensagens de commit, feita para reduzir o risco do autor (pessoa física).

Esta revisão foi feita por análise de documentos. Não é parecer de advogado
inscrito na OAB e não substitui um. Os pontos da última seção devem ser levados
a um advogado humano antes de publicar o site ou de começar a vender.

Convenção: **verificado** significa que o texto da lei, da decisão ou da página
foi lido na fonte indicada em 13/12/2026; **não verificado** significa que não
foi possível ler a fonte primária.

## Decisão do autor: portfólio com licença comercial do código (13/12/2026)

- O projeto passa a ser só portfólio. **Não haverá venda de relatórios a
  consumidores.** Os rascunhos de venda foram para `docs/juridico/arquivo/` e
  saíram do README e do roteiro. Os riscos 9 (venda de relatórios) e a parte
  "venda de relatórios" do item 9 da lista para o advogado deixam de se
  aplicar enquanto essa decisão valer.
- O autor pode vender **licenças comerciais de uso do código** a empresas. O
  código segue sob PolyForm Noncommercial 1.0.0 e os dados derivados da ANEEL
  sob ODbL 1.0. Modelo de contrato em `docs/juridico/modelo-licenca-comercial.md`
  (rascunho, revisar com advogado). O contrato cobre só o código; os dados
  seguem a ODbL, que já permite uso comercial.
- Novo risco: contrato de licença com empresa (garantias, responsabilidade,
  tributos). Medidas no modelo: sem garantias, limitação de responsabilidade
  ao valor pago, dados fora do objeto. Pendência: advogado e contador antes da
  primeira assinatura.

## Novo visual (13/12/2026)

- O botão de tema das páginas de leitura guarda a escolha (claro ou escuro)
  no armazenamento local do navegador. Não é dado pessoal, não sai do
  aparelho e não identifica ninguém; a política de privacidade foi atualizada
  para dizer isso. Continuam sem cookies, analítica ou recursos de terceiros.
- As fontes (Fraunces e Public Sans, licença SIL Open Font License 1.1) são
  servidas pelo próprio site, sem Google Fonts: nenhum IP vai a terceiros.
- A política de segurança de conteúdo ganhou `style-src 'self'` e
  `font-src 'self'` para os arquivos de estilo e de fonte do próprio site.
- O GSAP é distribuído sob a licença "Standard 'No Charge'" da GreenSock
  (https://gsap.com/standard-license), que permite uso gratuito, inclusive
  comercial, com restrições para ferramentas que concorram com o Webflow. O
  projeto não é uma ferramenta desse tipo. Ver `docs/adr/0004-gsap-so-para-coreografia.md`.

## Atualização de 13/12/2026 (segunda rodada)

- **Autos de infração:** a tabela agora traz só os autos lavrados pela ANEEL
  (coluna `SigAgenteFiscalizador`) contra as distribuidoras que atuam somente no
  Paraná (Copel Distribuição, Cocel e Pacto Energia PR). Saíram os cinco autos
  da agência de São Paulo e, por cautela, todos os autos da Energisa
  Sul-Sudeste e da CPFL Santa Cruz, porque o arquivo não informa o estado de
  cada auto. A mudança está no registro de correções do site.
- **ODbL:** os dados derivados da ANEEL (`data/processed/` e os arquivos de
  dados do site) ficam sob ODbL 1.0 ([LICENSE-DATA.md](LICENSE-DATA.md)); o
  código segue sob PolyForm Noncommercial. Todo gráfico com dados da ANEEL e
  o rodapé de todas as páginas trazem "Contém dados da ANEEL, disponibilizados
  sob a licença ODbL 1.0" (o verificador do site recusa figura sem o aviso). Os
  rascunhos de venda dizem que se vende o relatório pronto, não a base.
- **INMET:** a condição de uso foi confirmada e citada literalmente: "o uso e
  aplicação desses dados é de responsabilidade do usuário" (notícia de
  26/06/2024,
  https://portal.inmet.gov.br/noticias/saiba-como-acessar-os-dados-meteorol%C3%B3gicos-dispon%C3%ADveis-no-site-do-inmet).
- **Contato:** mantidas as issues do GitHub e o prazo de 10 dias úteis; há um
  campo `EMAIL_DE_CONTATO` em `site/src/configuracao_do_site.ts`, vazio, que
  aparece na política de correções quando preenchido.
- **Push autorizado e feito** depois dos testes (hash no STATUS.md).

## 1. Resumo executivo

- **Risco geral: baixo**, desde que o site continue descritivo. O conteúdo é
  feito de números agregados de bases públicas oficiais, com fonte e data em
  cada gráfico, sem adjetivos, sem atribuição de causa ou culpa, sem pessoas
  físicas e sem tema político.
- **O maior risco encontrado era um erro de fato**, já corrigido: a página
  inicial dizia que, em 2025, "eram 167 conjuntos" acima do limite de DEC,
  quando eram 35 de 167. Atribuir a uma empresa um descumprimento que os dados
  não mostram é exatamente o que gera responsabilidade civil (Código Civil,
  arts. 186 e 927). O erro está no histórico do GitHub (publicado no push
  anterior) e ainda não está corrigido lá: a correção é local e depende de um
  novo push, que não fiz (condição de parada).
- **Criado:** páginas de correções e manifestações (com registro público e
  oferta de publicar manifestação das empresas), termos de uso e privacidade,
  com link no rodapé de todas as páginas; seção "Licenças e condições de uso"
  na metodologia; CNPJ de cada distribuidora; aviso sobre a natureza dos autos
  de infração; "Aviso legal" no README; rascunhos para a venda de relatórios em
  `docs/juridico/`.
- **LGPD:** o site não trata dados pessoais. Não há cookies, armazenamento no
  navegador, formulário que envie dados, analítica nem recurso de terceiros
  (verificado no site construído; detalhes na seção 5).
- **Licenças:** ANEEL (ODbL) verificada nos quatro conjuntos usados. BDGD,
  INMET e IBGE sem licença declarada ou sem acesso; usados com crédito à fonte,
  pela regra geral do Decreto nº 8.777/2016.

## 2. Matriz de riscos

| # | Risco | Gravidade | Base legal | Medida tomada | Pendência |
|---|---|---|---|---|---|
| 1 | Número errado atribuído às distribuidoras ("167 conjuntos acima do limite") | Alta | CC, arts. 186, 187 e 927; Súmula 227/STJ (dano moral de pessoa jurídica) | Corrigido para "35 dos 167"; registrado na página de correções; enviado ao GitHub | Nenhuma |
| 2 | Atribuição a empresa errada do mesmo grupo (Copel Distribuição x Copel GeT x holding) | Média | CC, arts. 186 e 927 | Cada distribuidora identificada pelo CNPJ dos arquivos da ANEEL; texto diz que os números não são de outras empresas do grupo | Nenhuma |
| 3 | Autos de infração lidos como condenação definitiva ou atribuídos ao Paraná sem ser | Média | CF, art. 5º, LV (contraditório no processo administrativo); CC, arts. 186 e 187 | Texto explica que o auto abre processo com defesa e recurso; só autos da ANEEL contra distribuidoras que atuam somente no Paraná; mudança registrada | Nenhuma |
| 4 | Leitura causal da comparação clima severo x tempo bom ("a distribuidora falha em tempo bom") | Média | CC, art. 187 (abuso no exercício da liberdade de expressão) | Os textos já dizem que a comparação é descritiva e não permite concluir a causa; README e termos reforçam | Nenhuma |
| 5 | Uso da marca das distribuidoras | Baixa | Lei 9.279/1996, art. 132, IV | Só uso nominativo; sem logotipo, cores ou fontes de marca; nenhuma marca no nome, domínio, títulos ou SEO | Nenhuma |
| 6 | Cópia de textos da ANEEL (gov.br sob CC BY-ND 3.0) | Baixa | Lei 9.610/1998, art. 29; licença CC BY-ND | Textos do site escritos pelo projeto; regra registrada na metodologia | Nenhuma |
| 7 | Uso de dados sem licença declarada (BDGD, INMET, IBGE) | Baixa | Decreto 8.777/2016, arts. 3º, IV, e 4º; Lei 12.527/2011 | Crédito à fonte em cada gráfico e na metodologia; condição de uso do INMET citada com link | Conferir os termos do IBGE (acesso bloqueado) |
| 7a | Descumprir a ODbL: banco derivado sem a mesma licença, obra sem aviso ou venda da base | Média | ODbL 1.0, seções 4.2, 4.3, 4.4 e 4.5; Lei 9.610/1998, art. 29 | LICENSE-DATA.md com ODbL 1.0 e crédito à ANEEL; aviso em todo gráfico e página; termos de venda vendem só o relatório pronto | Advogado confirmar (seção 9, item 9) |
| 8 | Tratamento de dados pessoais | Baixa hoje | Lei 13.709/2018 | Sem coleta; política de privacidade publicada; anexo pronto para vendas | Revisar o anexo antes de vender |
| 9 | Venda de relatórios sem informações obrigatórias (não se aplica: venda descartada em 13/12/2026) | Nenhuma enquanto não houver venda | CDC, arts. 6º, III, 31 e 49; Decreto 7.962/2013, art. 2º | Rascunhos de termos e oferta com escopo, limites, arrependimento e foro | Advogado e contador antes de vender |
| 10 | Pedido de direito de resposta | Baixa | Lei 13.188/2015, arts. 2º e 3º | Política de correções oferece publicar a manifestação com o mesmo destaque | Nenhuma |
| 11 | Conflito com o contrato de trabalho do autor | Desconhecida | CLT, art. 482, c; Lei 9.609/1998, art. 4º | Nenhuma (depende do contrato) | Autor verificar — seção 6 |
| 12 | E-mail pessoal do autor visível nos commits públicos | Baixa | — | Nenhuma | Decisão do autor (reescrever histórico é condição de parada) |

## 3. Auditoria do discurso e tabela de reescritas

**Método.** Leitura do texto visível de todas as páginas geradas (página
inicial, ranking, clima, metodologia, seus direitos, páginas de municípios),
títulos, legendas, rótulos do mapa, metadados de SEO (`title`, `description`,
`og:*`), README e mensagens de commit; busca por termos de risco (negligência,
descaso, péssimo, criminoso, culpa, pior, caos, apagão, denúncia, irregular,
privatização, governo, partido, eleição, nomes de políticos).

**Resultado.**

- Nenhum adjetivo depreciativo, ironia, atribuição de causa ou de culpa.
- Nenhuma pessoa física identificável (diretores, funcionários, consumidores,
  políticos).
- Nenhuma menção a partido, eleição, política ou privatização.
- Mensagens de commit: nenhuma com juízo de valor sobre empresas.
- Os títulos e descrições de SEO não usam marca de distribuidora.

**Reescritas aplicadas:**

| Arquivo | Trecho original | Risco | Base legal | Trecho reescrito |
|---|---|---|---|---|
| `site/src/pages/index.astro` | "Em 2025, o último ano completo, eram 167 conjuntos." | Fato errado atribuído às distribuidoras | CC, arts. 186 e 927 | "Em 2025, o último ano completo, eram 35 dos 167 conjuntos." |
| `site/src/pages/index.astro` (autos de infração) | "Autos de infração registrados [...] O valor após recursos aparece como 'não informado'..." | Leitura do auto como condenação definitiva; autos de outro estado | CF, art. 5º, LV; CC, art. 187 | Acrescentado: autos com "ARSESP" são da agência de São Paulo; "Um auto de infração abre um processo administrativo em que a distribuidora pode se defender e recorrer; ele não é, por si só, uma decisão final." |
| `site/src/pages/metodologia.astro` | "Entram todas as distribuidoras com concessão no Paraná: Copel Distribuição; Cocel; ..." | Atribuição a empresa errada do mesmo grupo | CC, arts. 186 e 927 | Nome seguido do CNPJ; "os números são dessa empresa distribuidora, e não de outras empresas do mesmo grupo (geração, transmissão ou holding)." |
| `site/src/pages/metodologia.astro` | "Os dados da ANEEL são publicados [...] sob a licença ODbL." (só ANEEL) | Situação das outras fontes não registrada | Decreto 8.777/2016; Lei 9.610/1998 | Seção "Licenças e condições de uso dos dados", fonte por fonte |
| `site/src/configuracao_do_site.ts` (rodapé de todas as páginas) | "Não tem vínculo com as distribuidoras, com a ANEEL nem com qualquer órgão público." | Aviso incompleto | CDC, art. 6º, III (informação clara) | "Não tem vínculo com as distribuidoras, com a ANEEL, o INMET, o IBGE nem com qualquer outro órgão público." |
| `README.md` | "e se a distribuidora cumpre os limites da ANEEL." | Juízo de conformidade sobre a empresa | CC, art. 187 | "e como os indicadores de cada conjunto elétrico se comparam aos limites definidos pela ANEEL." |
| `README.md` | "Quem mora no Paraná conhece a cena: o vento aperta, a luz pisca e a casa fica no escuro." | Sugere causa (vento → queda), contra o caráter descritivo | — | "Falta de energia é uma experiência comum para quem mora no Paraná." |
| `README.md` | "Os dados em si pertencem às suas fontes oficiais e seguem as condições de cada uma." | Impreciso sobre licenças | Decreto 8.777/2016 | Licença de cada fonte e separação entre a licença do código e a dos dados |
| `README.md` | Seção "Aviso" curta | Faltavam uso nominativo, natureza descritiva, correções, privacidade | Lei 9.279/1996, art. 132, IV; CDC, art. 6º, III | Seção "Aviso legal" |

**Mantido de propósito (avaliado, sem risco relevante):**

- "Ranking dos conjuntos elétricos": ordena pelo DEC apurado dividido pelo
  limite da ANEEL, com o critério explicado na própria página. É comparação de
  números públicos, não avaliação da empresa.
- "acima do limite": fato verificável na fonte (DEC apurado > limite publicado).
- Página "Seus direitos": resume canais oficiais, com aviso de que não
  substitui as regras nem orientação jurídica. Os links da Copel Distribuição
  são identificados como tal (uso nominativo).

## 4. Dados e licenças

| Fonte | Licença ou condição | Situação | Onde |
|---|---|---|---|
| ANEEL: indicadores de continuidade, interrupções, indqual-municipio, autos de infração | ODbL (`license_id: odc-odbl`) | Verificado na API do portal (ex.: https://dadosabertos.aneel.gov.br/api/3/action/package_show?id=indicadores-coletivos-de-continuidade-dec-e-fec, idem para os outros três) | Metodologia, README, rodapé |
| ANEEL: BDGD (ArcGIS) | Nenhuma declarada (`licenseInfo: null`) | Verificado em https://www.arcgis.com/sharing/rest/content/items/5b9890585186452c8e78dfac89bf9519?f=json | Metodologia, README |
| Portal gov.br da ANEEL (textos) | CC BY-ND 3.0 | Verificado no rodapé de https://www.gov.br/aneel/pt-br | Metodologia (textos não copiados) |
| INMET, dados históricos | Nenhuma licença nem condição de uso encontrada | Não encontrado em https://portal.inmet.gov.br/dadoshistoricos e páginas ligadas. A frase "o uso dos dados é responsabilidade do usuário", citada no pedido, **não foi encontrada** nas páginas consultadas, por isso não aparece no site | Metodologia, README |
| IBGE, malha e Censo 2022 | Não verificado | Os portais do IBGE recusaram o acesso automatizado (HTTP 403) | Metodologia diz que será conferido antes da publicação |
| Regra geral | Livre utilização com crédito à fonte | Verificado: Decreto 8.777/2016, art. 3º, IV ("permissão irrestrita de reuso das bases de dados publicadas em formato aberto"), e art. 4º, caput e § 1º — https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2016/decreto/d8777.htm | — |

Cada gráfico mostra fonte com link e data de atualização: o verificador do site
(`npm run verificar`) recusa figura sem fonte ou sem data.

## 5. LGPD

**O que o site carrega (verificado no HTML e no JavaScript construídos):**

- Arquivos: só do próprio site (páginas, um script do mapa, `mapa/dados.json`,
  `mapa/conjuntos.json`). A política de segurança de conteúdo
  (`default-src 'none'; script-src 'self'; connect-src 'self'`) impede o
  navegador de carregar qualquer recurso de outro endereço.
- Fontes: as do sistema; nenhuma fonte externa.
- Cookies, `localStorage`, `sessionStorage`, `sendBeacon`, analítica: nenhum.
- Formulário: só a busca do mapa, que roda no navegador e não envia nada
  (`form-action 'none'`).
- Links externos (só navegam quando clicados): ANEEL, INMET, IBGE, gov.br,
  Copel, Consumidor.gov.br, Procon-PR.
- Dados publicados: agregados por conjunto, município ou estado. Os únicos
  campos de coordenada são das estações do INMET. Nenhum dado identifica
  consumidor ou unidade consumidora.

**Fora do controle do projeto:** o serviço de hospedagem registra IP e dados
técnicos de acesso. A política de privacidade diz isso. Pela Lei 12.965/2014,
art. 15, a guarda obrigatória de registros por 6 meses recai sobre o provedor
pessoa jurídica com fins econômicos (verificado no Planalto). Não encontrei
orientação específica da ANPD para esse caso (não verificado).

**Documentos:** política de privacidade publicada em `/privacidade/`; anexo para
quando houver venda em `docs/juridico/anexo-de-privacidade-para-vendas.md`
(controlador, bases legais do art. 7º, retenção, direitos do art. 18, canal do
titular, que continua obrigatório para agente de pequeno porte: Resolução
CD/ANPD nº 2/2022, art. 11, § 1º, verificado em
https://www.gov.br/anpd/pt-br/documentos-e-publicacoes/regulamentacoes-da-anpd/resolucao-cd-anpd-no-2-de-27-de-janeiro-de-2022).

## 6. Riscos do autor (para você verificar; não decidi nada)

1. **Contrato de trabalho.** Leia as cláusulas de exclusividade, conflito de
   interesses, confidencialidade e propriedade intelectual. A CLT, art. 482, c,
   prevê justa causa por negociação habitual que concorra com o empregador ou
   prejudique o serviço. A Lei 9.609/1998, art. 4º, dá ao empregador o programa
   desenvolvido durante o contrato quando ele decorre da natureza do cargo ou
   usa recursos do empregador; o § 2º deixa com o empregado o que for feito sem
   relação com o contrato e sem recursos do empregador. Recomendação: trabalhar
   no projeto só fora do expediente, em computador, conta e internet próprios.
   Se o seu empregador atua em energia, dados para o setor elétrico ou presta
   serviço a distribuidoras, converse com um advogado antes de publicar.
2. **Formalização ao vender.** Venda recorrente de relatórios é atividade
   econômica: avalie com um contador MEI ou Simples Nacional (a atividade de
   "relatórios de dados" pode não estar na lista do MEI), emissão de nota fiscal
   e impostos. Com CNPJ, a oferta passa a exigir os dados do Decreto
   7.962/2013, art. 2º.
3. **Período eleitoral.** Não impulsione com pagamento conteúdo que critique
   empresas ligadas ao poder público ou gestores, sobretudo em ano de eleição
   (a propaganda eleitoral paga na internet tem regras próprias na Lei
   9.504/1997). O site, como está, não trata de política.
4. **Nome do projeto.** Antes de vender, pesquise no INPI se "Caiu a Luz" ou
   "Cadê a luz?" já são marcas registradas na classe de serviços de informação.
   Não fiz essa busca.
5. **E-mail nos commits.** Seu e-mail pessoal está nos commits públicos. Para
   tirá-lo seria preciso reescrever o histórico e forçar o push.

## 7. Decisões que dependem de você (não fiz)

Resolvidas na segunda rodada: push autorizado e feito; autos de outros
estados retirados; prazo de 10 dias úteis mantido; issues do GitHub mantidas,
com campo de e-mail configurável e ainda vazio.

1. **E-mail de contato.** Quando criar um e-mail para o projeto, preencha
   `EMAIL_DE_CONTATO` em `site/src/configuracao_do_site.ts`. Uma empresa pode
   preferir notificar por e-mail ou correspondência.

## 8. Pesquisa

**Ações contra quem publicou análises de dados públicos.** Não encontrei
notícia de ação ou notificação da Copel, da ANEEL, do INMET ou do IBGE contra
pessoas ou sites por esse motivo (duas buscas; não encontrar não prova que não
exista).

**Marco Civil, art. 19, após os Temas 987 e 533 (STF).**

- Mérito julgado em 26/06/2025 nos RE 1.037.396 (Tema 987) e RE 1.057.258
  (Tema 533): art. 19 declarado parcialmente inconstitucional; regra geral
  passa a ser a responsabilidade após notificação (art. 21) para conteúdo
  ilícito de terceiros, mantida a exigência de ordem judicial para crimes
  contra a honra. Verificado em
  https://noticias.stf.jus.br/postsnoticias/stf-define-parametros-para-responsabilizacao-de-plataformas-por-conteudos-de-terceiros/
  e no Informativo 1184 (https://www.stf.jus.br/arquivo/informativo/documento/informativo1184.htm).
- Embargos concluídos em 17/06/2026, com prazo de 60 dias para medidas
  estruturais. Verificado em
  https://noticias.stf.jus.br/postsnoticias/plataformas-terao-60-dias-para-implementar-medidas-estruturais-decide-stf/
- **Não verificado:** a redação final literal da tese após os embargos (o PDF
  https://noticias.stf.jus.br/wp-content/uploads/2026/06/MCI_tese.pdf não pôde
  ser lido).
- **Consequência para o projeto:** o art. 19 e a tese tratam de conteúdo de
  terceiros. O site publica conteúdo próprio; o autor responde como autor
  (Código Civil, arts. 186, 187 e 927), sem a proteção do art. 19. Essa é uma
  conclusão a partir do texto, não de um precedente. Se o site abrir
  comentários, passa a ser provedor quanto a eles.

**STJ, plataformas que reúnem e classificam informação (Reclame Aqui, 2026).**
REsp 2.225.111/SP, 3ª Turma, rel. Min. Villas Bôas Cueva: a plataforma não
responde automaticamente por avaliações negativas de consumidores; exigir
checagem prévia seria censura; pode responder por falha própria, como associar
reclamações à empresa errada. Verificado em
https://www.stj.jus.br/sites/portalp/Paginas/Comunicacao/Noticias/2026/23102026-Site-Reclame-Aqui-nao-pode-ser-automaticamente-responsabilizado-por-avaliacoes-negativas-de-consumidores-.aspx
(notícia de 23/10/2026). A data do julgamento (1º/09/2026) vem de fonte
secundária (https://www.dizerodireito.com.br/2026/10/o-reclame-aqui-nao-responde.html)
e não foi conferida no acórdão. **Lição para o projeto:** o risco está em
atribuir um dado à empresa errada, por isso o CNPJ em cada distribuidora.

**STJ, dano moral de pessoa jurídica.** A Súmula 227 admite dano moral de pessoa
jurídica, mas julgados recentes exigem prova de abalo à honra objetiva:
EDcl no AgInt no AREsp 1.901.781/MG, 4ª Turma, rel. Min. Raul Araújo, julgado
em 08/06/2026 (verificado em fonte secundária do TJDFT:
https://www.tjdft.jus.br/consultas/jurisprudencia/jurisprudencia-em-temas/dano-moral-no-tjdft/legitimidade/indenizacao-por-danos-morais-a-pessoa-juridica);
AREsp 2.267.828, 5ª Turma (notícia de 03/11/2023 no Conjur:
https://www.conjur.com.br/2023-nov-03/dano-moral-crime-empresa-depende-comprovacao/;
data do julgamento não verificada). **Não verificado:** acórdão do STJ de 2023
em diante especificamente sobre divulgação de informação verdadeira sobre
empresa; não encontrei.

**Dispositivos conferidos no Planalto:** Lei 9.279/1996, art. 132, IV; CDC, art.
49; Decreto 7.962/2013, art. 2º; Lei 13.188/2015, arts. 2º e 3º (direito de
resposta, prazo de 60 dias, aplicável a "veículo de comunicação social"); CC,
arts. 186, 187 e 927; CF, art. 5º, IV, IX e XIV, e art. 220; LGPD, art. 4º, I e
II, "a"; Lei 12.965/2014, arts. 15 e 19.

## 9. Levar a um advogado humano

0. O modelo de licença comercial do código (`docs/juridico/modelo-licenca-comercial.md`)
   antes da primeira assinatura, incluindo a tributação da receita de licenças.

1. Se o site, por ser de uma pessoa física e sem fins econômicos hoje, está
   fora da LGPD pelo art. 4º, I, e o que muda quando começar a vender.
2. Se a Lei 13.188/2015 (direito de resposta) alcança um site independente como
   este ("veículo de comunicação social"), e como responder a uma notificação.
3. Os termos de venda e a página de oferta (`docs/juridico/`), em especial a
   aplicação do direito de arrependimento (CDC, art. 49) a relatório digital já
   baixado.
4. O contrato de trabalho do autor (seção 6, item 1).
5. A tabela de autos de infração, em especial os autos de outros estados
   (seção 7, item 2).
6. A página "Seus direitos", que resume regras da ANEEL para consumidores.
7. Uma busca de marca no INPI antes de vender sob o nome "Caiu a Luz".
8. A redação final da tese dos Temas 987 e 533, que não consegui ler.
9. **ODbL.** (a) Se publicar `data/processed/` e os arquivos de dados do site
   sob ODbL 1.0 cumpre a obrigação de compartilhar o banco de dados derivado
   (seção 4.4), inclusive quanto aos dados de outras fontes que estão nos
   mesmos arquivos (BDGD, INMET, IBGE). (b) Se a venda de relatórios em PDF
   como obra produzida (seção 4.5), com o aviso e com os dados livres no
   repositório, é compatível com a ODbL, e se os relatórios precisam apontar
   para uma versão do banco de dados usada em cada um.
