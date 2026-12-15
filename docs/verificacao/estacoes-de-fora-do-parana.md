# Estações de fora do Paraná: antes e depois

Até 14/12/2026 o pipeline só extraía dos arquivos anuais do INMET as estações
do Paraná, embora a metodologia diga que as estações são ordenadas pela
distância até o centro de cada município, sem restringir o estado. Agora
entram também as estações automáticas de Santa Catarina, São Paulo e Mato
Grosso do Sul que estão nos mesmos arquivos anuais
(`config/projeto.toml`, `unidades_federativas`).

- Continuam valendo até 3 estações por município, a até 100 km; a mais
  próxima entra sempre, e hoje fica a no máximo 83 km (Mauá da Serra).
- 121 dos 399 municípios mudaram a lista de estações; em
  36 deles a estação mais próxima passou a ser de outro estado.
- Toledo não muda.
- **Os números desta página são os de 14/12/2026, no dia da troca.** Eles medem o
  efeito daquela correção; os valores atuais estão nas páginas dos municípios.
- Razão (interrupções por dia em clima severo ÷ em tempo bom) e percentual em
  tempo bom com os limiares em uso, de 01/01/2020 (ou da criação do conjunto
  mais antigo) a 31/12/2025. "Dias sem dado" são os dias em que nenhuma
  estação da lista serviu para classificar o dia.

Os números "antes" já incluem as correções anteriores desta verificação
(sensibilidade, exposição e hora do INMET); a diferença na tabela vem só da
troca de estações. Uma estação mais próxima nem sempre mede melhor: em
alguns municípios os dias sem dado aumentam, porque a estação nova tem mais
falhas, e nesses dias vale a seguinte da lista.

| Município | Estação mais próxima antes | Estação mais próxima agora | Razão | % em tempo bom | Dias sem dado |
|---|---|---|---|---|---|
| Adrianópolis | Colombo/PR (B806), 69 km | Barra do Turvo/SP (A746), 45 km | 2,80 → 2,70 | 96,5% → 97,6% | 1 → 0 |
| Agudos do Sul | Curitiba/PR (A807), 65 km | Rio Negrinho/SC (A862), 36 km | 3,69 → 4,44 | 91,0% → 89,9% | 1 → 1 |
| Altônia | Icaraima/PR (A824), 65 km | Itaquirai/MS (A752), 56 km | 3,50 → 3,34 | 79,2% → 84,4% | 255 → 616 |
| Alvorada do Sul | Paranapoema/PR (A850), 92 km | Rancharia/SP (A718), 57 km | 2,37 → 2,87 | 85,4% → 92,4% | 329 → 0 |
| Andirá | Nova Fatima/PR (A842), 54 km | Ourinhos/SP (A716), 44 km | 1,98 → 2,58 | 86,7% → 81,5% | 338 → 625 |
| Barra do Jacaré | Joaquim Tavora/PR (A821), 50 km | Ourinhos/SP (A716), 35 km | 2,29 → 3,33 | 85,6% → 79,6% | 106 → 313 |
| Barracão | Planalto/PR (A855), 62 km | Dionisio Cerqueira/SC (A848), 11 km | 2,97 → 2,94 | 81,7% → 83,4% | 627 → 54 |
| Bela Vista do Paraíso | Nova Fatima/PR (A842), 81 km | Rancharia/SP (A718), 75 km | 2,80 → 2,91 | 90,1% → 91,9% | 329 → 6 |
| Bom Jesus do Sul | Planalto/PR (A855), 53 km | Dionisio Cerqueira/SC (A848), 16 km | 2,97 → 3,01 | 81,7% → 83,5% | 627 → 62 |
| Bom Sucesso do Sul | Dois Vizinhos/PR (A843), 50 km | Novo Horizonte/SC (A816), 36 km | 3,06 → 3,10 | 82,0% → 82,7% | 213 → 200 |
| Cambará | Joaquim Tavora/PR (A821), 59 km | Ourinhos/SP (A716), 25 km | 1,91 → 2,57 | 85,9% → 81,2% | 338 → 625 |
| Campo do Tenente | Curitiba/PR (A807), 72 km | Rio Negrinho/SC (A862), 31 km | 3,30 → 3,38 | 91,9% → 92,3% | 1 → 6 |
| Flor da Serra do Sul | Dois Vizinhos/PR (A843), 63 km | Dionisio Cerqueira/SC (A848), 34 km | 3,14 → 2,91 | 81,9% → 83,8% | 213 → 68 |
| Florestópolis | Maringa/PR (A835), 79 km | Rancharia/SP (A718), 73 km | 3,29 → 3,25 | 90,3% → 91,1% | 335 → 6 |
| Guaraqueçaba | Morretes/PR (A873), 54 km | Barra do Turvo/SP (A746), 31 km | 2,54 → 2,38 | 94,2% → 97,1% | 1 → 0 |
| Guaratuba | Morretes/PR (A873), 35 km | Itapoa/SC (A851), 32 km | 2,34 → 2,49 | 93,9% → 92,1% | 1 → 0 |
| Jacarezinho | Joaquim Tavora/PR (A821), 40 km | Ourinhos/SP (A716), 20 km | 2,29 → 3,33 | 85,6% → 79,6% | 106 → 313 |
| Manfrinópolis | Dois Vizinhos/PR (A843), 51 km | Dionisio Cerqueira/SC (A848), 36 km | 3,12 → 2,91 | 82,0% → 84,1% | 627 → 62 |
| Marmeleiro | Dois Vizinhos/PR (A843), 61 km | Novo Horizonte/SC (A816), 30 km | 3,13 → 3,09 | 81,7% → 83,6% | 213 → 68 |
| Matinhos | Morretes/PR (A873), 38 km | Itapoa/SC (A851), 37 km | 1,86 → 2,27 | 95,1% → 92,7% | 1 → 0 |
| Pato Branco | Clevelandia/PR (A876), 42 km | Novo Horizonte/SC (A816), 32 km | 2,73 → 2,98 | 82,0% → 83,1% | 213 → 200 |
| Paula Freitas | General Carneiro/PR (A875), 55 km | Major Vieira/SC (A864), 55 km | 3,05 → 3,08 | 93,8% → 87,5% | 31 → 52 |
| Pinhal de São Bento | Planalto/PR (A855), 42 km | Dionisio Cerqueira/SC (A848), 34 km | 2,97 → 3,01 | 81,7% → 83,5% | 627 → 62 |
| Piên | Curitiba/PR (A807), 75 km | Rio Negrinho/SC (A862), 21 km | 3,73 → 4,44 | 90,9% → 89,9% | 1 → 1 |
| Porecatu | Paranapoema/PR (A850), 75 km | Rancharia/SP (A718), 61 km | 2,49 → 3,15 | 84,7% → 91,7% | 335 → 0 |
| Primeiro de Maio | Nova Fatima/PR (A842), 80 km | Rancharia/SP (A718), 55 km | 2,61 → 2,87 | 87,9% → 92,4% | 1695 → 1 |
| Quitandinha | Curitiba/PR (A807), 57 km | Rio Negrinho/SC (A862), 39 km | 3,47 → 3,79 | 91,5% → 91,4% | 1 → 1 |
| Renascença | Dois Vizinhos/PR (A843), 60 km | Novo Horizonte/SC (A816), 22 km | 3,13 → 3,16 | 81,7% → 82,4% | 213 → 200 |
| Ribeirão Claro | Joaquim Tavora/PR (A821), 33 km | Ourinhos/SP (A716), 30 km | 2,46 → 4,60 | 85,3% → 77,1% | 106 → 106 |
| Rio Negro | Sao Mateus do Sul/PR (A874), 74 km | Rio Negrinho/SC (A862), 20 km | 3,28 → 3,81 | 95,7% → 90,8% | 39 → 66 |
| Salgado Filho | Planalto/PR (A855), 57 km | Dionisio Cerqueira/SC (A848), 27 km | 2,94 → 3,01 | 81,8% → 83,5% | 627 → 62 |
| Santo Antônio do Sudoeste | Planalto/PR (A855), 40 km | Dionisio Cerqueira/SC (A848), 24 km | 2,90 → 3,02 | 82,0% → 83,5% | 371 → 62 |
| Sengés | Ventania/PR (A872), 77 km | Itapeva/SP (A714), 65 km | 2,99 → 3,06 | 92,5% → 91,6% | 418 → 92 |
| São Jorge do Patrocínio | Icaraima/PR (A824), 50 km | Itaquirai/MS (A752), 40 km | 3,47 → 3,34 | 79,7% → 84,4% | 258 → 616 |
| Tijucas do Sul | Curitiba/PR (A807), 52 km | Itapoa/SC (A851), 51 km | 2,92 → 2,46 | 92,8% → 92,7% | 1 → 0 |
| Vitorino | Clevelandia/PR (A876), 48 km | Novo Horizonte/SC (A816), 15 km | 2,74 → 2,98 | 81,9% → 83,1% | 228 → 200 |
