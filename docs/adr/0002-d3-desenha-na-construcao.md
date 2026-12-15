# 0002. O D3 desenha mapas e gráficos na construção do site

**Contexto.** O mapa tem 399 municípios. Desenhá-lo no navegador exigiria
baixar a malha geográfica e o d3-geo, e a página ficaria vazia até o script
rodar.

**Decisão.** A malha do IBGE é simplificada (`topojson-simplify`) e projetada
com o d3-geo uma única vez, na construção. O HTML já traz o `<svg>` com cada
município como link para a sua página. No navegador, os módulos do D3 que
sobram (zoom, seleção, transição, escalas) só ligam a interação por cima do
desenho pronto. O mesmo vale para os gráficos de barras e colunas.

**Alternativas descartadas.** Leaflet, Mapbox ou MapLibre: pesados, com
mapas de fundo de terceiros (chave de API, envio de IP a outros servidores) e
sem funcionar sem JavaScript. Plotly: mais de 1 MB por página.

**Consequências.** O mapa aparece com a primeira pintura e é testado sem
JavaScript. Os dados do mapa interativo (30 kB comprimidos) e a camada de
conjuntos elétricos (27 kB, só quando pedida) chegam depois.
