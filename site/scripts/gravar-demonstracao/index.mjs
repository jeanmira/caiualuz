/**
 * Grava a demonstração do site (a partir do build de produção, em dist) e gera
 * os três arquivos de docs/capturas:
 *
 * - demo-readme.gif: os melhores momentos, sem títulos; 800 px, de 8 a 12
 *   quadros por segundo, paleta otimizada, até 5 MB, para abrir logo no README;
 * - demo-completa.mp4: o site inteiro em capítulos; H.264, 1280 x 720, 30
 *   quadros por segundo, sem áudio, até 5 MB (o limite de um arquivo no repositório), com 2 s de título no começo e 3 s de
 *   encerramento com o nome do projeto e o link do repositório;
 * - demo-celular.mp4: a versão de celular, com toques.
 *
 * Uso, a partir da pasta site/, depois de "npm run build":
 *   FFMPEG=/caminho/do/ffmpeg npm run demonstracao
 * (sem a variável, usa o "ffmpeg" do sistema). Para regravar só uma parte,
 * passe os nomes depois de "--": npm run demonstracao -- gif celular
 *
 * A gravação usa o screencast do Chromium (quadros JPEG com o horário de cada
 * um), que tem qualidade melhor que o vídeo padrão do Playwright.
 */
import { execFileSync } from "node:child_process";
import { mkdirSync, mkdtempSync, rmSync, statSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";

import { chromium } from "playwright";

import { SCRIPT_DO_CURSOR } from "./cursor.mjs";
import { encenarCelular, encenarDemonstracaoCompleta, encenarGifDoReadme } from "./roteiro.mjs";
import { iniciarServidor } from "./servidor.mjs";

const PASTA_DO_SITE = path.resolve("dist");
const PASTA_DAS_CAPTURAS = path.resolve("..", "docs", "capturas");
const FFMPEG = process.env.FFMPEG ?? "ffmpeg";
const ENDERECO_DO_REPOSITORIO = "github.com/jeanmira/caiualuz";
const TAMANHO_MAXIMO_DO_GIF_EM_BYTES = 5 * 1000 * 1000;
// Arquivos grandes pesam em todo clone do repositório e travam o envio.
const TAMANHO_MAXIMO_DO_VIDEO_EM_BYTES = 5 * 1000 * 1000;
// Do mais nítido ao mais comprimido; vale o primeiro que couber no limite.
const QUALIDADES_DO_VIDEO = ["24", "26", "28", "30", "32"];
const TELAS = {
  computador: { width: 1440, height: 900, escala: 1, celular: false },
  celular: { width: 390, height: 844, escala: 2, celular: true },
};

function rodarFfmpeg(argumentos) {
  execFileSync(FFMPEG, ["-hide_banner", "-loglevel", "error", "-y", ...argumentos], { stdio: "inherit" });
}

/**
 * Grava um roteiro em uma tela e devolve o arquivo de vídeo intermediário (sem perdas visíveis).
 * O estúdio junta o que toda gravação compartilha: navegador, endereço do site e pasta temporária.
 */
async function gravarTela({ navegador, endereco, pastaTemporaria }, nomeDaTela, roteiro, nomeDaGravacao) {
  const tela = TELAS[nomeDaTela];
  const contexto = await navegador.newContext({
    viewport: { width: tela.width, height: tela.height },
    deviceScaleFactor: tela.escala,
    isMobile: tela.celular,
    hasTouch: tela.celular,
  });
  await contexto.addInitScript(SCRIPT_DO_CURSOR);
  const pagina = await contexto.newPage();
  const sessao = await contexto.newCDPSession(pagina);
  const pastaDosQuadros = path.join(pastaTemporaria, nomeDaGravacao);
  mkdirSync(pastaDosQuadros);
  const quadros = [];
  sessao.on("Page.screencastFrame", async ({ data, metadata, sessionId }) => {
    const arquivo = path.join(pastaDosQuadros, `${String(quadros.length).padStart(5, "0")}.jpg`);
    writeFileSync(arquivo, Buffer.from(data, "base64"));
    quadros.push({ arquivo, momento: metadata.timestamp });
    await sessao.send("Page.screencastFrameAck", { sessionId });
  });
  // Sem maxWidth e maxHeight o Chromium entrega os quadros em pixels de CSS;
  // assim a tela de celular sai na densidade real (2x).
  await sessao.send("Page.startScreencast", {
    format: "jpeg",
    quality: 92,
    everyNthFrame: 1,
    maxWidth: tela.width * tela.escala,
    maxHeight: tela.height * tela.escala,
  });
  await roteiro(pagina, endereco, tela);
  await sessao.send("Page.stopScreencast");
  await contexto.close();
  return montarVideoDosQuadros(quadros, path.join(pastaTemporaria, `${nomeDaGravacao}.mp4`));
}

/** Junta os quadros respeitando o tempo real entre eles e normaliza para 30 quadros por segundo. */
function montarVideoDosQuadros(quadros, destino) {
  const linhas = quadros.flatMap((quadro, posicao) => {
    const proximo = quadros[posicao + 1];
    const duracao = proximo ? Math.max(0.001, proximo.momento - quadro.momento) : 0.5;
    return [`file '${quadro.arquivo}'`, `duration ${duracao.toFixed(4)}`];
  });
  const ultimo = quadros.at(-1);
  linhas.push(`file '${ultimo.arquivo}'`);
  const lista = `${destino}.txt`;
  writeFileSync(lista, linhas.join("\n"));
  rodarFfmpeg([
    "-f", "concat", "-safe", "0", "-i", lista,
    // Os quadros JPEG vêm em faixa de cor cheia; o vídeo sai na faixa padrão
    // (yuv420p), que todo reprodutor entende.
    "-vf", "fps=30,scale=trunc(iw/2)*2:trunc(ih/2)*2:out_range=tv,format=yuv420p",
    "-c:v", "libx264", "-preset", "slow", "-crf", "12", "-pix_fmt", "yuv420p", destino,
  ]);
  return destino;
}

/** Desenha os cartões de título e de encerramento com as fontes do próprio site. */
async function desenharCartoes(navegador, endereco, pastaTemporaria) {
  const pagina = await navegador.newPage({ viewport: { width: 1920, height: 1080 } });
  await pagina.goto(endereco);
  await pagina.evaluate(() => document.fonts.ready);
  const cartoes = {
    titulo: { texto: "Caiu a Luz", subtitulo: "As quedas de energia do Paraná em dados públicos" },
    encerramento: { texto: "Caiu a Luz", subtitulo: ENDERECO_DO_REPOSITORIO },
  };
  const arquivos = {};
  for (const [nome, cartao] of Object.entries(cartoes)) {
    await pagina.evaluate(({ texto, subtitulo }) => {
      document.body.innerHTML = "";
      const quadro = document.createElement("div");
      quadro.style.cssText =
        "position:fixed;inset:0;display:grid;place-content:center;gap:28px;text-align:center;background:var(--cor-da-noite)";
      const titulo = document.createElement("div");
      titulo.textContent = texto;
      titulo.style.cssText =
        "font-family:var(--fonte-de-titulo);font-size:180px;font-weight:750;letter-spacing:-0.04em;line-height:1;color:var(--cor-da-luz);text-shadow:0 0 40px color-mix(in srgb,var(--cor-da-luz) 40%,transparent)";
      const linha = document.createElement("div");
      linha.textContent = subtitulo;
      linha.style.cssText = "font-family:var(--fonte-de-texto);font-size:44px;color:#bdb4a6";
      quadro.append(titulo, linha);
      document.body.append(quadro);
    }, cartao);
    arquivos[nome] = path.join(pastaTemporaria, `cartao-${nome}.png`);
    await pagina.screenshot({ path: arquivos[nome] });
  }
  await pagina.close();
  return arquivos;
}

function gerarGif(videoDoGif) {
  const destino = path.join(PASTA_DAS_CAPTURAS, "demo-readme.gif");
  // Se passar do limite, cai para menos quadros por segundo; a largura (e a
  // legibilidade do texto) não muda.
  for (const quadrosPorSegundo of [12, 10, 8]) {
    const filtro =
      `fps=${quadrosPorSegundo},scale=800:-1:flags=lanczos,split[original][copia];` +
      "[copia]palettegen=max_colors=64:stats_mode=diff[paleta];" +
      "[original][paleta]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle";
    rodarFfmpeg(["-i", videoDoGif, "-filter_complex", filtro, "-loop", "0", destino]);
    if (statSync(destino).size <= TAMANHO_MAXIMO_DO_GIF_EM_BYTES) return { destino, quadrosPorSegundo };
  }
  throw new Error("O GIF passou de 5 MB mesmo com 8 quadros por segundo: encurte o roteiro.");
}

function gerarDemonstracaoCompleta(videoDoComputador, cartoes) {
  const destino = path.join(PASTA_DAS_CAPTURAS, "demo-completa.mp4");
  // 1440 x 900 cabe em 720 de altura como 1152 x 720; as laterais ficam com o fundo do site.
  for (const qualidade of QUALIDADES_DO_VIDEO) {
    rodarFfmpeg([
      "-loop", "1", "-t", "2", "-framerate", "30", "-i", cartoes.titulo,
      "-i", videoDoComputador,
      "-loop", "1", "-t", "3", "-framerate", "30", "-i", cartoes.encerramento,
      "-filter_complex",
      "[0:v]scale=1280:720:flags=lanczos,setsar=1,format=yuv420p[titulo];" +
        "[1:v]scale=-2:720:flags=lanczos,pad=1280:720:(ow-iw)/2:0:color=0x02020c,setsar=1,fps=30,format=yuv420p[gravacao];" +
        "[2:v]scale=1280:720:flags=lanczos,setsar=1,format=yuv420p[encerramento];" +
        "[titulo][gravacao][encerramento]concat=n=3:v=1:a=0[saida]",
      "-map", "[saida]", "-an", "-r", "30", "-c:v", "libx264", "-preset", "veryslow", "-crf", qualidade,
      "-pix_fmt", "yuv420p", "-movflags", "+faststart", destino,
    ]);
    if (statSync(destino).size <= TAMANHO_MAXIMO_DO_VIDEO_EM_BYTES) return destino;
  }
  throw new Error("A demonstração completa passou de 5 MB: encurte o roteiro.");
}

function gerarVideoDoCelular(videoDoCelular) {
  const destino = path.join(PASTA_DAS_CAPTURAS, "demo-celular.mp4");
  rodarFfmpeg([
    "-i", videoDoCelular, "-an", "-r", "30", "-c:v", "libx264", "-preset", "slow", "-crf", "24",
    "-pix_fmt", "yuv420p", "-movflags", "+faststart", destino,
  ]);
  return destino;
}

async function principal() {
  mkdirSync(PASTA_DAS_CAPTURAS, { recursive: true });
  const pastaTemporaria = mkdtempSync(path.join(tmpdir(), "demonstracao-"));
  const { servidor, endereco } = await iniciarServidor(PASTA_DO_SITE);
  const navegador = await chromium.launch();
  const estudio = { navegador, endereco, pastaTemporaria };
  try {
    const pedidos = process.argv.slice(2);
    const gravar = (nome) => pedidos.length === 0 || pedidos.includes(nome);
    const arquivos = [];
    if (gravar("completa")) {
      const video = await gravarTela(estudio, "computador", encenarDemonstracaoCompleta, "completa");
      arquivos.push(gerarDemonstracaoCompleta(video, await desenharCartoes(navegador, endereco, pastaTemporaria)));
    }
    if (gravar("gif")) {
      const gif = gerarGif(await gravarTela(estudio, "computador", encenarGifDoReadme, "gif"));
      console.log(`GIF com ${gif.quadrosPorSegundo} quadros por segundo.`);
      arquivos.push(gif.destino);
    }
    if (gravar("celular")) {
      arquivos.push(gerarVideoDoCelular(await gravarTela(estudio, "celular", encenarCelular, "celular")));
    }
    for (const arquivo of arquivos) {
      console.log(`${path.relative(process.cwd(), arquivo)}: ${(statSync(arquivo).size / 1024 / 1024).toFixed(1)} MB`);
    }
  } finally {
    await navegador.close();
    servidor.close();
    rmSync(pastaTemporaria, { recursive: true, force: true });
  }
}

await principal();
