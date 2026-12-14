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

export async function iniciarServidor(pastaDoSite) {
  const servidor = createServer((pedido, resposta) => {
    let arquivo;
    try {
      arquivo = path.join(pastaDoSite, decodeURIComponent(new URL(pedido.url ?? "/", "http://localhost").pathname));
    } catch {
      resposta.writeHead(400).end();
      return;
    }
    // Nenhum endereço com ".." sai da pasta do site.
    if (arquivo !== pastaDoSite && !arquivo.startsWith(pastaDoSite + path.sep)) {
      resposta.writeHead(403).end();
      return;
    }
    if (existsSync(arquivo) && statSync(arquivo).isDirectory()) arquivo = path.join(arquivo, "index.html");
    if (!existsSync(arquivo)) {
      resposta.writeHead(404).end();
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
