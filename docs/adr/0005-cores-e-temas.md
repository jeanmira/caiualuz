# 0005. Escala Inferno, tema claro para leitura e escuro para impacto

**Contexto.** O mapa e os gráficos precisam ser lidos por quem tem
daltonismo, impressos em cinza e vistos em telas ruins. O site mistura telas
curtas de impacto (abertura, mapa) e textos longos (metodologia, direitos).

**Decisão.**

- Toda cor sai da escala **Inferno** do d3-scale-chromatic, da família da
  viridis: perceptualmente uniforme, com luminosidade sempre crescendo e
  legível com daltonismo. Ela vai do quase preto ao amarelo claro, a ideia do
  site ("do escuro à luz"). Nenhum degradê feito à mão.
- O mapa usa o trecho 0,24 a 0,98 da escala, em seis faixas com número
  parecido de municípios. O **acento** único é o extremo claro da escala
  (#f8fb9a), sempre com outro sinal junto: hachura e contorno nos conjuntos
  acima do limite, contorno no município da história, rótulos em texto.
- **Polaridade:** a página inicial é escura (telas curtas, o mapa "acende").
  As páginas de leitura são claras por padrão, porque texto corrido em
  polaridade positiva (escuro sobre claro) é lido com mais precisão; o tema
  escuro é opcional, segue o sistema e tem botão que troca sem recarregar.
- As contas são código testado (`src/cores/acessibilidade_das_cores.ts`):
  contraste WCAG, simulação de protanopia, deuteranopia e tritanopia, tons de
  cinza e distância perceptual entre faixas vizinhas. O relatório está em
  `docs/acessibilidade-das-cores.md`.

**Referências.**

- Smith, N. e van der Walt, S. (2015). *A Better Default Colormap for
  Matplotlib*. SciPy 2015 (origem da viridis, magma e inferno).
- Crameri, F., Shephard, G. E. e Heron, P. J. (2020). The misuse of colour in
  science communication. *Nature Communications*, 11, 5444.
- Machado, G. M., Oliveira, M. M. e Fernandes, L. A. F. (2009). A
  physiologically-based model for simulation of color vision deficiency.
  *IEEE Transactions on Visualization and Computer Graphics*, 15(6).
- Piepenbrock, C., Mayr, S., Mund, I. e Buchner, A. (2013). Positive display
  polarity is advantageous for both younger and older adults. *Ergonomics*,
  56(7).
- W3C (2023). *Web Content Accessibility Guidelines (WCAG) 2.2*, critérios
  1.4.1, 1.4.3 e 1.4.11.
- Ottosson, B. (2020). *A perceptual color space for image processing*
  (OKLab).

**Consequências.** Todo texto passa de 4,5:1 nos três fundos. A faixa mais
escura do mapa fica a 1,6:1 do fundo escuro; por isso os municípios têm
contorno e todo valor também está em texto (dica, rótulo e tabela).
