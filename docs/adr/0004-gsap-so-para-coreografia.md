# 0004. GSAP só para a coreografia, com rolagem nativa

**Contexto.** A página inicial conta uma história em rolagem: o mapa fica
preso na tela enquanto os passos do texto passam, e cada passo muda o mapa.
Os requisitos: rolagem nativa, nada se mover com movimento reduzido, página
completa sem JavaScript e no máximo 90 kB de JavaScript comprimido.

**Decisão.**

- GSAP 3 com ScrollTrigger, SplitText e DrawSVG, importando só esses
  módulos, e só nas páginas que têm movimento.
- O D3 continua desenhando; o GSAP só decide o momento e a transição. Cada
  passo é uma função (`mostrarEstado`, `destacarConjuntosAcimaDoLimite`,
  `aproximarMunicipio`, `animarLinhaDoTempo`) que leva o mapa a um estado
  completo, chamada ao entrar no passo nos dois sentidos da rolagem.
- O mapa fica preso com `position: sticky`, e não com o `pin` do
  ScrollTrigger: o efeito é o mesmo, mas funciona sem JavaScript e com
  movimento reduzido, e não mexe na rolagem. O ScrollTrigger só dispara os
  passos.
- `gsap.matchMedia()` separa quem aceita movimento de quem pediu movimento
  reduzido. No segundo caso as durações viram zero: o mapa ainda troca de
  passo, mas sem transição; contadores e títulos aparecem prontos.
- Animações em `transform` e `opacity`. Exceções conscientes: o zoom do mapa
  é a transformação do grupo SVG (vetorial, nítida em qualquer escala) e as
  barras do gráfico de clima usam DrawSVG (traço de duas linhas).
- Sem ScrollSmoother.

**Licença.** GSAP sob a "Standard 'No Charge' License"
(https://gsap.com/standard-license): gratuita, inclusive para uso comercial;
não permite usar o GSAP em ferramentas que concorram com o Webflow, o que não
é o caso.

**Consequências.** Página inicial com 77 kB comprimidos (mapa e D3 com 26 kB,
GSAP e plugins com 49 kB, coreografia com 2 kB). Testes no navegador cobrem
os passos nos dois sentidos, o movimento reduzido e as larguras de 375, 768 e
1440 px.
