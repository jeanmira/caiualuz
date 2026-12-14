# 0001. Site estático com Astro, sem JavaScript por padrão

**Contexto.** O público principal abre o site no celular, muitas vezes no 4G.
Os dados mudam uma vez por semana. Não há conta de usuário nem nada a guardar.

**Decisão.** Astro em modo estático: cada página é HTML pronto, gerado na
construção. JavaScript só onde há interação ou movimento (página inicial,
páginas de município e ranking), carregado como módulo do próprio site. As
páginas de leitura (metodologia, direitos, textos legais) não carregam
JavaScript nenhum, a não ser um script de 1 kB para o botão de tema.

**Alternativas descartadas.** Observable Framework e Evidence desenham os
gráficos no navegador e entregam muito JavaScript. Next.js ou um backend
trariam servidor, custo e superfície de ataque sem ganho para dados semanais.

**Consequências.** Página inicial com 77 kB de JavaScript comprimido e
desempenho Lighthouse 96 no celular simulado; tudo legível sem JavaScript
(testado). A política de segurança de conteúdo pode ser estrita
(`script-src 'self'`, sem scripts embutidos). Interações mais ricas exigem
cuidado para não quebrar a versão sem JavaScript.
