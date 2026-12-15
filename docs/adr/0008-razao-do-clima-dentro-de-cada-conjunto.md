# 0008. Razão do clima dentro de cada conjunto

**Contexto.** O site dizia quantas vezes mais interrupções tem um dia de clima
severo somando todos os conjuntos elétricos e dividindo os dois grupos. Uma
auditoria de 15/12/2026 mostrou três problemas nessa conta:

- ela mistura conjuntos: os que têm mais interrupções pesam mais, e os dias
  severos não se distribuem por igual entre eles nem entre os meses do ano;
- a unidade é o registro do arquivo, e um mesmo temporal pode gerar vários
  registros no mesmo conjunto; isso não estava declarado;
- os dias dos meses que faltam no arquivo (junho de 2025 da Copel Distribuição
  e agosto de 2022 da Cocel) contavam como dias com zero interrupções.

**Decisão.**

- Os dias dos meses ausentes saem da comparação. Numa página com conjuntos de
  mais de uma distribuidora, sai o mês em que falta qualquer uma, mesmo que o
  conjunto dela já estivesse extinto (hoje, só em Ribeirão Claro).
- O número destacado do estado passa a comparar cada conjunto com ele mesmo:
  interrupções dos dias severos divididas pelas que haveria se, em cada conjunto,
  esses dias tivessem a média dos dias de tempo bom dele.
- O site mostra, ao lado, os seis valores de duas unidades (registro e instante
  de início) e três comparações (tudo somado, por conjunto, por conjunto e mês).

**Consequências.** Com os limiares em uso, a razão vai de 3,4 (tudo somado) para
3,1 (cada conjunto com ele mesmo). Com as outras escolhas fica entre 2,5 e 3,0.
Em todas, o dia de clima severo tem mais interrupções; o tamanho do número
depende do método, e o site diz isso. A segunda implementação usa as mesmas
definições: ela confere a conta, e não a escolha do método.
