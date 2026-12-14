/*
 * Tema claro ou escuro das páginas de leitura.
 *
 * Este arquivo roda antes da primeira pintura (script clássico no <head>, sem
 * "defer"), para a página não piscar no tema errado. Sem JavaScript, vale a
 * preferência do sistema (prefers-color-scheme) e o botão fica escondido.
 * A escolha fica só neste navegador: não identifica ninguém e não sai do
 * aparelho.
 */
(function aplicarTemaEscolhido() {
  var CHAVE_DA_ESCOLHA = "caiu-a-luz:tema";
  var raiz = document.documentElement;

  // A página inicial é sempre escura: o tema não muda nela.
  if (raiz.dataset.aparencia === "noite") return;

  var escolhaGuardada = lerEscolha();
  if (escolhaGuardada === "claro" || escolhaGuardada === "escuro") {
    raiz.dataset.tema = escolhaGuardada;
  }

  document.addEventListener("DOMContentLoaded", function ligarBotao() {
    var botao = document.querySelector("[data-trocar-tema]");
    if (!botao) return;
    botao.hidden = false;
    mostrarEstado(botao);
    // Sem escolha guardada, o tema segue o sistema: o botão acompanha a mudança.
    window.matchMedia("(prefers-color-scheme: dark)").addEventListener("change", function () {
      mostrarEstado(botao);
    });
    botao.addEventListener("click", function trocarTema() {
      var proximoTema = temaEmUso() === "escuro" ? "claro" : "escuro";
      raiz.dataset.tema = proximoTema;
      guardarEscolha(proximoTema);
      mostrarEstado(botao);
    });
  });

  function temaEmUso() {
    if (raiz.dataset.tema) return raiz.dataset.tema;
    return window.matchMedia("(prefers-color-scheme: dark)").matches ? "escuro" : "claro";
  }

  function mostrarEstado(botao) {
    botao.setAttribute("aria-pressed", String(temaEmUso() === "escuro"));
  }

  // O navegador pode bloquear o armazenamento (modo privado, por exemplo); o
  // tema continua funcionando, só não é lembrado.
  function lerEscolha() {
    try {
      return window.localStorage.getItem(CHAVE_DA_ESCOLHA);
    } catch (erroDeArmazenamento) {
      return null;
    }
  }

  function guardarEscolha(tema) {
    try {
      window.localStorage.setItem(CHAVE_DA_ESCOLHA, tema);
    } catch (erroDeArmazenamento) {
      // Sem armazenamento, a escolha vale só para esta página.
    }
  }
})();
