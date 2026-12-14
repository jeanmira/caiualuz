/**
 * Roteiro da demonstração, com Toledo como fio condutor (20 a 30 segundos):
 * abertura, contador, os passos do mapa preso, a linha do tempo, a busca no
 * mapa livre e um corte para a página de Toledo.
 *
 * A rolagem é suave e a digitação tem ritmo humano; as pausas dão tempo de
 * ler cada cena.
 */

const NOME_DA_BUSCA = "Toledo";
const INTERVALO_ENTRE_TECLAS_EM_MILISSEGUNDOS = 120;

/** Rola a página até o alvo em uma curva suave (começa e termina devagar). */
async function rolarSuavemente(pagina, seletor, { deslocamento = 0, duracao = 1100 } = {}) {
  await pagina.evaluate(
    ([seletorDoAlvo, deslocamentoExtra, duracaoTotal]) =>
      new Promise((resolver) => {
        const alvo = document.querySelector(seletorDoAlvo);
        const inicio = window.scrollY;
        const destino = alvo.getBoundingClientRect().top + window.scrollY + deslocamentoExtra;
        const comeco = performance.now();
        const suavizar = (fracao) => (fracao < 0.5 ? 4 * fracao ** 3 : 1 - (-2 * fracao + 2) ** 3 / 2);
        function passo(agora) {
          const fracao = Math.min(1, (agora - comeco) / duracaoTotal);
          window.scrollTo(0, inicio + (destino - inicio) * suavizar(fracao));
          if (fracao < 1) requestAnimationFrame(passo);
          else resolver();
        }
        requestAnimationFrame(passo);
      }),
    [seletor, deslocamento, duracao],
  );
}

/** Deslocamento que põe o meio de um passo da história na linha que dispara o passo. */
function deslocamentoDoPasso(alturaDaTela) {
  return -alturaDaTela * 0.25;
}

export async function encenarRoteiro(pagina, endereco, { alturaDaTela, celular }) {
  const pausar = (milissegundos) => pagina.waitForTimeout(milissegundos);

  // a. Abertura: "Caiu a Luz" acende.
  await pagina.goto(endereco);
  await pausar(2600);

  // b. O contador sobe.
  await rolarSuavemente(pagina, "#o-numero", { deslocamento: -alturaDaTela * 0.12 });
  await pausar(2100);

  // c. O mapa preso passa pelos passos: estado, conjuntos acima do limite e Toledo.
  for (const passo of ["estado", "acima-do-limite", "municipio"]) {
    await rolarSuavemente(pagina, `[data-passo="${passo}"]`, { deslocamento: deslocamentoDoPasso(alturaDaTela) });
    await pausar(passo === "municipio" ? 2400 : 1700);
  }

  // d. A linha do tempo de Toledo anima ano a ano, conforme a rolagem.
  await rolarSuavemente(pagina, '[data-passo="linha-do-tempo"]', { deslocamento: deslocamentoDoPasso(alturaDaTela) });
  await rolarSuavemente(pagina, '[data-passo="linha-do-tempo"]', {
    deslocamento: alturaDaTela * 0.55,
    duracao: 2600,
  });
  await pausar(600);

  // e. No mapa livre: busca por "Toledo", autocompletar, zoom e painel.
  // A busca fica no alto da tela e o mapa logo abaixo, para o zoom aparecer inteiro.
  await rolarSuavemente(pagina, "[data-busca]", { deslocamento: -alturaDaTela * (celular ? 0.1 : 0.04), duracao: 1400 });
  await pausar(500);
  const campoDeBusca = pagina.locator("[data-campo-de-busca]");
  await campoDeBusca.click();
  await campoDeBusca.pressSequentially(NOME_DA_BUSCA, { delay: INTERVALO_ENTRE_TECLAS_EM_MILISSEGUNDOS });
  await pausar(500);
  await campoDeBusca.press("Enter");
  await pausar(2600);

  // f. Corte para a página de Toledo, com os gráficos se desenhando.
  await pagina.goto(`${endereco}municipio/toledo/`);
  await pausar(1000);
  await rolarSuavemente(pagina, "main figure", { deslocamento: -alturaDaTela * 0.15, duracao: 1200 });
  await pausar(1900);
}
