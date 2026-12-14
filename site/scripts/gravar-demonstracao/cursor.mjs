/**
 * Cursor e toques visíveis na gravação. O Playwright move o mouse sem
 * desenhar nada na tela; este script, injetado em cada página, desenha uma
 * seta que segue o mouse, um anel curto a cada clique e, no celular, um
 * círculo a cada toque. Só existe na gravação: o site não tem nada disso.
 */
export const SCRIPT_DO_CURSOR = `
(() => {
  const CAMADA_POR_CIMA_DE_TUDO = "2147483647";
  function criarCursor() {
    const seta = document.createElement("div");
    seta.innerHTML =
      '<svg width="24" height="24" viewBox="0 0 24 24"><path d="M3 2 L3 19 L8 14.5 L11.5 22 L14.5 20.6 L11 13.4 L17.5 13.4 Z" fill="#ffffff" stroke="#111111" stroke-width="1.4" stroke-linejoin="round"/></svg>';
    Object.assign(seta.style, {
      position: "fixed", left: "0", top: "0", width: "24px", height: "24px", zIndex: CAMADA_POR_CIMA_DE_TUDO,
      pointerEvents: "none", transform: "translate(-100px, -100px)", filter: "drop-shadow(0 1px 2px rgba(0,0,0,.45))",
    });
    document.documentElement.append(seta);
    return seta;
  }
  function mostrarAnel(x, y, tamanho, cor) {
    const anel = document.createElement("div");
    Object.assign(anel.style, {
      position: "fixed", left: x - tamanho / 2 + "px", top: y - tamanho / 2 + "px", width: tamanho + "px", height: tamanho + "px",
      borderRadius: "50%", border: "3px solid " + cor, background: cor.replace("1)", "0.18)"), zIndex: CAMADA_POR_CIMA_DE_TUDO,
      pointerEvents: "none", transition: "transform 380ms ease-out, opacity 380ms ease-out", transform: "scale(0.4)", opacity: "1",
    });
    document.documentElement.append(anel);
    requestAnimationFrame(() => { anel.style.transform = "scale(1.4)"; anel.style.opacity = "0"; });
    setTimeout(() => anel.remove(), 450);
  }
  function ligar() {
    const seta = window.matchMedia("(pointer: coarse)").matches ? null : criarCursor();
    document.addEventListener("mousemove", (evento) => {
      if (seta) seta.style.transform = "translate(" + evento.clientX + "px, " + evento.clientY + "px)";
    }, true);
    document.addEventListener("mousedown", (evento) => {
      if (seta) mostrarAnel(evento.clientX, evento.clientY, 34, "rgba(248, 251, 154, 1)");
    }, true);
    document.addEventListener("touchstart", (evento) => {
      for (const toque of evento.touches) mostrarAnel(toque.clientX, toque.clientY, 46, "rgba(255, 255, 255, 1)");
    }, true);
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", ligar);
  else ligar();
})();
`;
