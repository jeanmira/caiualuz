/**
 * Servidor de arquivos estáticos para os testes no navegador: serve a pasta
 * dist (o build de produção) como uma hospedagem de site estático.
 */
import { createReadStream, existsSync, statSync } from "node:fs";
import { createServer, type Server } from "node:http";
import type { AddressInfo } from "node:net";
import path from "node:path";

export const PASTA_DO_SITE = path.resolve("dist");
const TIPO_DE_CADA_EXTENSAO: Record<string, string> = {
  ".html": "text/html; charset=utf-8",
  ".js": "text/javascript; charset=utf-8",
  ".json": "application/json; charset=utf-8",
  ".svg": "image/svg+xml",
  ".woff2": "font/woff2",
};

/** Serve os arquivos da pasta dist, como uma hospedagem de site estático. */
export function criarServidorDeArquivos(): Server {
  return createServer((pedido, resposta) => {
    let arquivo: string;
    try {
      const caminhoPedido = decodeURIComponent(new URL(pedido.url ?? "/", "http://localhost").pathname);
      arquivo = path.join(PASTA_DO_SITE, caminhoPedido);
    } catch {
      // Endereço com codificação inválida, como "%E0%A4%A".
      resposta.writeHead(400).end();
      return;
    }
    // Impede que um endereço com ".." leia arquivos de fora da pasta do site.
    if (arquivo !== PASTA_DO_SITE && !arquivo.startsWith(PASTA_DO_SITE + path.sep)) {
      resposta.writeHead(403).end();
      return;
    }
    if (existsSync(arquivo) && statSync(arquivo).isDirectory()) arquivo = path.join(arquivo, "index.html");
    if (!existsSync(arquivo)) {
      resposta.writeHead(404).end();
      return;
    }
    resposta.writeHead(200, {
      "Content-Type": TIPO_DE_CADA_EXTENSAO[path.extname(arquivo)] ?? "application/octet-stream",
    });
    createReadStream(arquivo).pipe(resposta);
  });
}

/** Sobe o servidor numa porta livre e devolve o endereço base, terminado em "/". */
export async function iniciarServidor(servidor: Server): Promise<string> {
  await new Promise<void>((resolver) => servidor.listen(0, "127.0.0.1", resolver));
  return `http://127.0.0.1:${(servidor.address() as AddressInfo).port}/`;
}
