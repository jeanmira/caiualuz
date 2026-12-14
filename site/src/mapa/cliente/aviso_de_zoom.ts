/**
 * Aviso discreto que aparece quando a pessoa rola sobre o mapa sem Ctrl (ou
 * ⌘, no Mac): a página rola, e o aviso explica como ampliar.
 */

const TEMPO_NA_TELA_EM_MILISSEGUNDOS = 1600;

export interface AvisoDeZoom {
  mostrar(): void;
}

function ehMac(): boolean {
  return /Mac|iPhone|iPad/.test(navigator.platform || navigator.userAgent);
}

export function criarAvisoDeZoom(elemento: HTMLElement): AvisoDeZoom {
  elemento.textContent = `Use ${ehMac() ? "⌘" : "Ctrl"} + rolagem para ampliar`;
  let temporizador: number | undefined;
  return {
    mostrar() {
      elemento.hidden = false;
      elemento.classList.add("visivel");
      window.clearTimeout(temporizador);
      temporizador = window.setTimeout(() => {
        elemento.classList.remove("visivel");
        elemento.hidden = true;
      }, TEMPO_NA_TELA_EM_MILISSEGUNDOS);
    },
  };
}
