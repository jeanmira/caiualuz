import assert from "node:assert/strict";
import test from "node:test";

import { extrairTextoVisivel } from "../scripts/verificar_ortografia.mjs";

test("o texto visível sai sem marcação, scripts e estilos, com as entidades decodificadas", () => {
  const html =
    '<style>.conteudo{}</style><p class="superficie">Interrup&#231;&#245;es em <strong>Toledo</strong> &amp; regi&#xe3;o</p><script>const botao = 1;</script>';

  assert.equal(extrairTextoVisivel(html).replace(/\s+/g, " ").trim(), "Interrupções em Toledo & região");
});
