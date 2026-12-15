# 0004. GSAP só para a coreografia, presa à rolagem

**Contexto.** A página inicial conta o Paraná em três passos e, quando a
pessoa escolhe um município, a história dele. O mapa fica preso na tela
enquanto os passos passam. Requisitos: rolagem nativa; as cenas acompanham a
rolagem nos dois sentidos; o mapa nunca perde a cor; nada se move com
movimento reduzido; página completa sem JavaScript; no máximo 90 kB de
JavaScript comprimido.

**Decisão.**

- GSAP 3 com ScrollTrigger, SplitText e DrawSVG, só nas páginas que têm
  movimento. O D3 continua desenhando tudo na construção; o GSAP só decide o
  momento e a transição.
- **Cenas presas à rolagem (scrub, com suavização de 0,6 s).** Os blocos de
  texto entram e saem com opacidade e deslocamento; a hachura dos conjuntos
  acima do limite cresce conjunto a conjunto; a linha do tempo interpola a cor
  de cada município entre um ano e o seguinte; o zoom no município escolhido
  aproxima conforme a rolagem; números e gráficos contam e se desenham, e se
  desfazem ao voltar.
- **Snap suave** só quando a rolagem para a menos de 12% de uma tela do
  centro de um passo; longe dos centros não há snap, para a pessoa poder parar
  em qualquer ano da linha do tempo.
- **Mapa sempre colorido.** As cenas animam só o destaque (hachura, contorno,
  opacidade de no mínimo 55%), o zoom e a cor do ano. A cor é a única exceção
  à regra de animar só `transform` e `opacity`.
- O mapa fica preso com `position: sticky`, e não com o `pin` do
  ScrollTrigger: o efeito é o mesmo, funciona sem JavaScript e com movimento
  reduzido, e não mexe na rolagem.
- **Movimento reduzido.** A coreografia é montada dentro de um
  `gsap.context` e refeita quando a preferência muda. Sem movimento, cada
  passo só troca o atributo `data-estado` do mapa e o CSS aplica o estado
  final, sem transição. Uma nota explica por que nada se move e oferece ligar
  as animações só naquela visita (nada é guardado).
- **Escolha do município** pelo endereço (`?municipio=toledo`), com
  `history.pushState` e o evento `popstate`: dá para compartilhar e funciona
  com voltar e avançar.
- A montagem acontece em momentos ociosos do navegador (`requestIdleCallback`),
  e o ScrollTrigger recalcula as posições depois das fontes e do carregamento.
- Sem ScrollSmoother.

**Licença.** GSAP sob a "Standard 'No Charge' License"
(https://gsap.com/standard-license): gratuita, inclusive para uso comercial;
não permite usar o GSAP em ferramentas que concorram com o Webflow, o que não
é o caso.

**Consequências.** Página inicial com 85 kB comprimidos e desempenho
dentro dos mínimos do Lighthouse CI. Testes no navegador (Chromium e Firefox)
conferem valores intermediários no meio das cenas, a volta ao rolar para
cima, que nenhum município fica sem cor em nenhum passo nem no meio das
transições, a escolha pelo endereço com voltar e avançar, e o movimento
reduzido.

**Revisão de 15/12/2026.** Números e gráficos deixaram de ser presos à rolagem.
Quem parava de rolar no meio do caminho lia um valor errado como se fosse o
dado: em 1920 x 1080, a página de Toledo mostrava DEC de 1,39 h no lugar de
6,45 h. Agora eles tocam uma vez, por tempo, quando chegam à tela, e terminam
sempre no valor do dado; ao imprimir, vão direto para o fim. Só as cenas do mapa
continuam presas à rolagem.
