/**
 * Servidor local da pasta dist, só para a gravação: a demonstração mostra
 * exatamente o site construído, sem depender de outro terminal aberto.
 */
import { createReadStream, existsSync, statSync } from "node:fs";
import { createServer } from "node:http";
import path from "node:path";

const TIPO_DE_CADA_EXTENSAO = {
  ".html": "text/html; charset=utf-8",
  ".js": "text/javascript; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".json": "application/json; charset=utf-8",
  ".svg": "image/svg+xml",
  ".woff2": "font/woff2",
};

/**
 * Devolve o arquivo da pasta do site pedido pelo endereço, ou o código HTTP de
 * erro: 400 para endereço malformado, 403 para quem tenta sair da pasta com
 * "..", 404 para o que não existe.
 */
function localizarArquivo(pastaDoSite, enderecoPedido) {
  let arquivo;
  try {
    arquivo = path.join(pastaDoSite, decodeURIComponent(new URL(enderecoPedido ?? "/", "http://localhost").pathname));
  } catch {
    return { erro: 400 };
  }
  if (arquivo !== pastaDoSite && !arquivo.startsWith(pastaDoSite + path.sep)) return { erro: 403 };
  if (existsSync(arquivo) && statSync(arquivo).isDirectory()) arquivo = path.join(arquivo, "index.html");
  return existsSync(arquivo) ? { arquivo } : { erro: 404 };
}

export async function iniciarServidor(pastaDoSite) {
  const servidor = createServer((pedido, resposta) => {
    const { arquivo, erro } = localizarArquivo(pastaDoSite, pedido.url);
    if (erro) {
      resposta.writeHead(erro).end();
      return;
    }
    resposta.writeHead(200, { "Content-Type": TIPO_DE_CADA_EXTENSAO[path.extname(arquivo)] ?? "application/octet-stream" });
    createReadStream(arquivo)
      .on("error", () => resposta.destroy())
      .pipe(resposta);
  });
  await new Promise((resolver) => servidor.listen(0, "127.0.0.1", resolver));
  return { servidor, endereco: `http://127.0.0.1:${servidor.address().port}/` };
}
