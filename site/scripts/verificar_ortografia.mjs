/**
 * Ortografia em português do texto visível do site e da documentação.
 *
 * Extrai o texto das páginas principais do build (sem marcação, estilos nem
 * scripts, que trazem nomes de classe e de arquivo) e confere com o cspell,
 * junto com o README, os guias de contribuição e os documentos em docs/. Os nomes próprios que vêm dos
 * dados (municípios, conjuntos elétricos e estações, muitos escritos sem
 * acento nos arquivos da ANEEL) entram num dicionário gerado a cada execução;
 * as demais palavras aceitas ficam em ortografia/palavras-do-projeto.txt.
 *
 * Execute "npm run build" antes.
 */
import { spawnSync } from "node:child_process";
import { mkdirSync, readdirSync, readFileSync, writeFileSync } from "node:fs";
import path from "node:path";
import { pathToFileURL } from "node:url";

const PASTA_DO_SITE = path.resolve("dist");
const PASTA_DOS_DADOS = path.resolve("..", "data", "processed");
const PASTA_DE_TRABALHO = path.resolve("ortografia", ".texto");
// Uma página de município basta: as outras 398 usam o mesmo modelo.
const PAGINAS_CONFERIDAS = ["index.html", "municipio/toledo/index.html"];
// O CLA.md fica de fora: metade dele está em inglês.
const DOCUMENTOS_DA_RAIZ = ["README.md", "CONTRIBUTING.md", "SECURITY.md", "CODE_OF_CONDUCT.md"];
const ENTIDADES = { "&amp;": "&", "&lt;": "<", "&gt;": ">", "&quot;": '"', "&#39;": "'", "&nbsp;": " " };

function listarPaginasDeLeitura() {
  return readdirSync(PASTA_DO_SITE, { withFileTypes: true })
    .filter((entrada) => entrada.isDirectory() && !["_astro", "municipio", "mapa"].includes(entrada.name))
    .map((entrada) => `${entrada.name}/index.html`);
}

function decodificarEntidade(entidade) {
  const numerica = /^&#(x?)([0-9a-f]+);$/i.exec(entidade);
  if (numerica) return String.fromCodePoint(Number.parseInt(numerica[2], numerica[1] ? 16 : 10));
  return ENTIDADES[entidade] ?? " ";
}

/** Texto que a pessoa vê na página: sem marcação, scripts, estilos e desenhos, com as entidades decodificadas. */
export function extrairTextoVisivel(html) {
  return html
    .replace(/<(script|style|svg)[\s\S]*?<\/\1>/g, " ")
    .replace(/<[^>]+>/g, " ")
    .replace(/&[a-z#0-9]+;/gi, decodificarEntidade)
    .replace(/[ \t]+/g, " ");
}

function gerarDicionarioDosDados() {
  const lerJson = (arquivo) => JSON.parse(readFileSync(path.join(PASTA_DOS_DADOS, arquivo), "utf-8"));
  const mapa = lerJson("mapa.json");
  const nomes = [
    ...mapa.municipios.map((municipio) => municipio.nome),
    ...mapa.conjuntos.map((conjunto) => conjunto.nome_do_conjunto),
    ...lerJson("clima_do_estado.json").estacoes.map((estacao) => estacao.nome),
  ];
  const palavras = new Set(nomes.flatMap((nome) => nome.split(/[^\p{L}]+/u)).filter((palavra) => palavra.length > 2));
  writeFileSync(path.resolve("ortografia", "nomes-dos-dados.txt"), [...palavras].sort().join("\n") + "\n");
}

function prepararTextosDasPaginas() {
  mkdirSync(PASTA_DE_TRABALHO, { recursive: true });
  return [...PAGINAS_CONFERIDAS, ...listarPaginasDeLeitura()].map((pagina) => {
    const destino = path.join(PASTA_DE_TRABALHO, `${pagina.replaceAll("/", "_")}.txt`);
    writeFileSync(destino, extrairTextoVisivel(readFileSync(path.join(PASTA_DO_SITE, pagina), "utf-8")));
    return destino;
  });
}

function principal() {
  gerarDicionarioDosDados();
  const documentos = [
    ...DOCUMENTOS_DA_RAIZ.map((arquivo) => path.resolve("..", arquivo)),
    ...readdirSync(path.resolve("..", "docs"), { recursive: true })
      .filter((arquivo) => String(arquivo).endsWith(".md"))
      .map((arquivo) => path.resolve("..", "docs", String(arquivo))),
  ];
  const RAIZ_DO_REPOSITORIO = path.resolve("..");
  const arquivos = [...prepararTextosDasPaginas(), ...documentos].map((arquivo) =>
    path.relative(RAIZ_DO_REPOSITORIO, arquivo),
  );
  // O cspell roda a partir da raiz do repositório: com caminhos fora da pasta em
  // que ele roda, ou em arquivos citados no .gitignore (os textos extraídos), ele
  // pula os arquivos em silêncio e termina como se estivesse tudo certo. Por isso
  // também se confere quantos arquivos ele de fato leu.
  const argumentos = ["--config", "site/cspell.json", "--no-gitignore", "--no-progress", "--show-context", ...arquivos];
  // O resumo ("Files checked: N") sai na saída de erro; as palavras, na saída padrão.
  const execucao = spawnSync(path.resolve("node_modules", ".bin", "cspell"), argumentos, {
    cwd: RAIZ_DO_REPOSITORIO,
    encoding: "utf-8",
  });
  if (execucao.status !== 0) {
    console.error(execucao.stdout, execucao.stderr);
    console.error("Há palavras desconhecidas. Corrija o texto ou, se a palavra estiver certa, acrescente-a a ortografia/palavras-do-projeto.txt.");
    process.exit(1);
  }
  const quantidadeConferida = Number(/Files checked: (\d+)/.exec(execucao.stdout + execucao.stderr)?.[1] ?? 0);
  if (quantidadeConferida !== arquivos.length) {
    console.error(`O cspell conferiu ${quantidadeConferida} de ${arquivos.length} arquivos.`);
    process.exit(1);
  }
  console.log(`Ortografia conferida em ${quantidadeConferida} arquivos.`);
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) principal();
