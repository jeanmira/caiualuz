/**
 * Gestos com ritmo humano para a gravação: o mouse anda em curva, acelera e
 * desacelera, nunca salta; a rolagem é suave; a digitação tem intervalos; os
 * títulos dos capítulos aparecem e somem na tela.
 */

const QUADROS_POR_SEGUNDO_DO_MOVIMENTO = 60;
const posicaoDoMouse = new WeakMap();

function suavizar(fracao) {
  return fracao < 0.5 ? 4 * fracao ** 3 : 1 - (-2 * fracao + 2) ** 3 / 2;
}

/** Leva o mouse até (x, y) numa curva de Bézier com um desvio leve, como a mão faz. */
export async function moverMouse(pagina, x, y, duracao = 700) {
  const inicio = posicaoDoMouse.get(pagina) ?? { x: x - 220, y: y + 160 };
  const desvio = { x: (y - inicio.y) * 0.18, y: (inicio.x - x) * 0.18 };
  const controle = { x: (inicio.x + x) / 2 + desvio.x, y: (inicio.y + y) / 2 + desvio.y };
  const passos = Math.max(8, Math.round((duracao / 1000) * QUADROS_POR_SEGUNDO_DO_MOVIMENTO));
  for (let passo = 1; passo <= passos; passo += 1) {
    const fracao = suavizar(passo / passos);
    const restante = 1 - fracao;
    const pontoX = restante * restante * inicio.x + 2 * restante * fracao * controle.x + fracao * fracao * x;
    const pontoY = restante * restante * inicio.y + 2 * restante * fracao * controle.y + fracao * fracao * y;
    await pagina.mouse.move(pontoX, pontoY);
    await pagina.waitForTimeout(duracao / passos);
  }
  posicaoDoMouse.set(pagina, { x, y });
}

async function centroDe(pagina, seletor) {
  const caixa = await pagina.locator(seletor).first().boundingBox();
  if (!caixa) throw new Error(`Elemento fora da tela: ${seletor}`);
  return { x: caixa.x + caixa.width / 2, y: caixa.y + caixa.height / 2 };
}

export async function passarSobre(pagina, seletor, duracao = 700) {
  const centro = await centroDe(pagina, seletor);
  await moverMouse(pagina, centro.x, centro.y, duracao);
}

export async function clicarEm(pagina, seletor, duracao = 700) {
  await passarSobre(pagina, seletor, duracao);
  await pagina.waitForTimeout(120);
  await pagina.mouse.down();
  await pagina.waitForTimeout(70);
  await pagina.mouse.up();
}

export async function tocarEm(pagina, seletor) {
  const centro = await centroDe(pagina, seletor);
  await pagina.touchscreen.tap(centro.x, centro.y);
}

export async function digitar(pagina, seletor, texto) {
  await pagina.locator(seletor).pressSequentially(texto, { delay: 130 });
}

/** Rola a página até o alvo, em curva suave; o deslocamento é somado à posição do alvo. */
export async function rolarAte(pagina, seletor, { deslocamento = 0, duracao = 1300 } = {}) {
  await pagina.evaluate(
    ([seletorDoAlvo, deslocamentoExtra, duracaoTotal]) =>
      new Promise((resolver) => {
        const alvo = document.querySelector(seletorDoAlvo);
        const inicio = window.scrollY;
        const destino = alvo.getBoundingClientRect().top + window.scrollY + deslocamentoExtra;
        const comeco = performance.now();
        const suave = (fracao) => (fracao < 0.5 ? 4 * fracao ** 3 : 1 - (-2 * fracao + 2) ** 3 / 2);
        function passo(agora) {
          const fracao = Math.min(1, (agora - comeco) / duracaoTotal);
          window.scrollTo(0, inicio + (destino - inicio) * suave(fracao));
          if (fracao < 1) requestAnimationFrame(passo);
          else resolver();
        }
        requestAnimationFrame(passo);
      }),
    [seletor, deslocamento, duracao],
  );
}

/** Título curto do capítulo, na parte de baixo da tela, por pouco mais de um segundo. */
export async function mostrarTitulo(pagina, texto, duracao = 1500) {
  await pagina.evaluate(
    ([conteudo, tempo]) => {
      const titulo = document.createElement("div");
      titulo.textContent = conteudo;
      Object.assign(titulo.style, {
        position: "fixed", left: "50%", bottom: "8%", zIndex: "2147483646", padding: "0.55em 1.1em",
        borderRadius: "999px", background: "rgba(2, 2, 12, 0.88)", border: "1px solid #f8fb9a", color: "#f8fb9a",
        font: "650 clamp(20px, 2.4vw, 34px)/1.2 'Fraunces Variable', Georgia, serif", transform: "translate(-50%, 12px)",
        opacity: "0", transition: "opacity 250ms ease, transform 250ms ease", pointerEvents: "none",
      });
      document.documentElement.append(titulo);
      requestAnimationFrame(() => { titulo.style.opacity = "1"; titulo.style.transform = "translate(-50%, 0)"; });
      setTimeout(() => { titulo.style.opacity = "0"; }, tempo - 250);
      setTimeout(() => titulo.remove(), tempo);
    },
    [texto, duracao],
  );
}

export function passo(nome) {
  return `[data-passo="${nome}"]`;
}
