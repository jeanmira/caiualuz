/**
 * Roda o Lighthouse CI sobre o build (pasta dist) com os mínimos de
 * lighthouserc.json. Usa o mesmo Chromium dos testes do Playwright, para a
 * medida ser igual na máquina de quem desenvolve e na integração contínua.
 *
 * O Lighthouse roda numa pasta temporária, apagada no fim: no WSL, o
 * chrome-launcher tenta usar a pasta temporária do Windows e, quando a
 * conversão do caminho falha, cria pastas de perfil com nome "C:\Users\..."
 * na pasta atual. Os relatórios continuam saindo em .lighthouseci/relatorios.
 */
import { spawnSync } from "node:child_process";
import { mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";

import { chromium } from "playwright";

const PASTA_DO_SITE = path.resolve(import.meta.dirname, "..");
const pastaDeTrabalho = mkdtempSync(path.join(tmpdir(), "lighthouse-"));

try {
  const resultado = spawnSync(
    path.join(PASTA_DO_SITE, "node_modules", ".bin", "lhci"),
    [
      "autorun",
      `--config=${path.join(PASTA_DO_SITE, "lighthouserc.json")}`,
      `--collect.staticDistDir=${path.join(PASTA_DO_SITE, "dist")}`,
      `--upload.outputDir=${path.join(PASTA_DO_SITE, ".lighthouseci", "relatorios")}`,
    ],
    { cwd: pastaDeTrabalho, stdio: "inherit", env: { ...process.env, CHROME_PATH: chromium.executablePath() } },
  );
  process.exitCode = resultado.status ?? 1;
} finally {
  rmSync(pastaDeTrabalho, { recursive: true, force: true });
}
