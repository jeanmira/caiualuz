# 0006. Tipografia editorial servida pelo próprio site

**Contexto.** O visual anterior usava a fonte do sistema e parecia genérico.
Fontes do Google Fonts enviariam o IP de cada visitante a terceiros (questão
de privacidade) e exigiriam abrir a política de segurança de conteúdo.

**Decisão.** Fraunces (títulos e números grandes, com eixo de tamanho óptico)
e Public Sans (texto e interface), ambas sob a SIL Open Font License 1.1,
instaladas pelo npm (@fontsource-variable) e servidas pelo próprio site.
Corpo de 17 a 18 px e coluna de cerca de 41 rem (de 60 a 75 caracteres por
linha).

**Consequências.** A política de segurança passou a permitir `font-src 'self'`
e `style-src 'self'`. Os arquivos de fonte vêm divididos por alfabeto
(`unicode-range`): o navegador só baixa o trecho latino usado em português.
