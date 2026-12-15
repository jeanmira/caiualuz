# 0007. Clima com estações de reserva e dias sem dado à parte

**Contexto.** A estação do INMET mais próxima de Toledo (A820) ficou sem medir
chuva e rajada em 277 dias de 2020 a 2025. Contar esses dias como "tempo bom" distorceria a
comparação entre clima severo e tempo bom.

**Decisão.**

- Dia sem medição suficiente (menos de 18 horas) fica "sem dado", fora das
  duas categorias. Uma hora só conta como medida se a estação registrou chuva
  e rajada (regra revista em 14/12/2026, depois da auditoria dos dados): com um
  dos sensores parado, um dia de chuva ou de vento forte passaria por tempo bom.
- Nesses dias vale a próxima estação automática mais próxima com medição, até
  3 estações a até 100 km (configurável). A página de cada município mostra
  as estações, a distância e em quantos dias cada uma valeu.
- Um registro severo da estação mais próxima vale mesmo com poucas horas
  medidas: uma estação mais distante não apaga o que foi medido perto.
- Análise de sensibilidade com nove combinações de limiares (chuva de 30, 40
  e 50 mm; rajada de 50, 60 e 70 km/h).

**Consequências.** Em Toledo os dias sem dado passam de 277 para 274: a segunda
estação (A825) raramente mede rajada, e por isso quase nunca serve de reserva.
Antes da revisão da regra, contando horas com só uma das medições, os dias sem
dado caíam de 213 para 30. Nas nove
combinações, comparando cada conjunto com ele mesmo ([0008](0008-razao-do-clima-dentro-de-cada-conjunto.md)),
um dia de clima severo tem de 2,4 a 3,3 vezes as interrupções de um dia de tempo bom, e de 77% a 92% das interrupções começam em dias de tempo
bom: a conclusão não depende do limiar escolhido. Os números cobrem 2020 a
2025; 2026 fica fora por causa do formato novo do arquivo de interrupções.
