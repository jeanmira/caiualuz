# Segurança

## Como reportar uma vulnerabilidade

**Não abra uma issue pública.** Use o canal privado do GitHub:

1. Abra a aba [Security](https://github.com/jeanmira/caiualuz/security) do repositório.
2. Clique em **Report a vulnerability**.
3. Descreva o problema, como reproduzir e o efeito que ele pode ter.

Só quem mantém o projeto vê o relato. O projeto é mantido por uma pessoa, no
tempo livre: a resposta pode levar alguns dias. Depois da correção, o relato pode
ser publicado com o crédito a quem encontrou, se a pessoa quiser.

## O que interessa

- Execução de código ou escrita fora da pasta de dados durante o download e o
  processamento dos arquivos.
- Script ou conteúdo de outra origem nas páginas do site.
- Workflow que dê permissão de escrita a uma PR de fora.
- Segredo ou dado pessoal no repositório.

Um número errado no site não é vulnerabilidade: abra uma issue do tipo
"Erro nos dados", com a fonte oficial.

## Versão atendida

Só o branch `main`.
