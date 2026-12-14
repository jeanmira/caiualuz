/**
 * Relatório de acessibilidade das cores do site, em Markdown.
 *
 * Execute com: node scripts/relatorio_de_cores.ts
 *
 * Confere o contraste WCAG de cada par de texto e fundo nos três fundos do
 * site (leitura claro, leitura escuro e a noite da página inicial) e avalia a
 * escala do mapa em cinco simulações de visão. As cores das variáveis de CSS
 * estão repetidas aqui de propósito: se alguém mudar uma no CSS e não aqui, o
 * relatório deixa de bater e a revisão percebe.
 */
import {
  avaliarEscalaSequencial,
  calcularContraste,
  TIPOS_DE_VISAO,
} from "../src/cores/acessibilidade_das_cores.ts";
import { COR_DA_LUZ, COR_DO_FUNDO_DO_MAPA, CORES_DAS_SERIES, montarCoresDasFaixas } from "../src/mapa/cores.ts";

// Mesmos valores de src/estilos/base.css (light-dark: claro, escuro).
const FUNDOS = {
  "leitura claro": "#f7f3ea",
  "leitura escuro": "#15121b",
  "noite (página inicial)": COR_DO_FUNDO_DO_MAPA,
};
const TEXTOS = {
  "leitura claro": { "texto principal": "#1c1a17", "texto secundário": "#575148", links: "#6a176e" },
  "leitura escuro": { "texto principal": "#f1ebdf", "texto secundário": "#bdb4a6", links: "#f8cd37" },
  "noite (página inicial)": {
    "texto principal": "#f1ebdf",
    "texto secundário": "#bdb4a6",
    "links e acento (luz)": "#f8cd37",
    "títulos e números (luz)": COR_DA_LUZ,
  },
} as const;
const GRAFICOS = {
  "leitura claro": [CORES_DAS_SERIES.principalNoFundoClaro, CORES_DAS_SERIES.secundariaNoFundoClaro],
  "leitura escuro": [CORES_DAS_SERIES.principalNoFundoEscuro, CORES_DAS_SERIES.secundariaNoFundoEscuro],
};
const CONTRASTE_MINIMO_DE_TEXTO = 4.5;
const CONTRASTE_MINIMO_DE_GRAFICO = 3;

function avaliar(contraste: number, minimo: number): string {
  return `${contraste.toFixed(2)} ${contraste >= minimo ? "passa" : "NÃO PASSA"}`;
}

const linhas: string[] = ["## Contraste de texto (WCAG 2.2, nível AA: 4,5)", "", "| Fundo | Texto | Contraste |", "|---|---|---|"];
for (const [fundo, textos] of Object.entries(TEXTOS)) {
  const corDoFundo = FUNDOS[fundo as keyof typeof FUNDOS];
  for (const [nome, cor] of Object.entries(textos)) {
    linhas.push(`| ${fundo} | ${nome} (${cor}) | ${avaliar(calcularContraste(cor, corDoFundo), CONTRASTE_MINIMO_DE_TEXTO)} |`);
  }
}
linhas.push("", "## Contraste das séries dos gráficos (WCAG 1.4.11: 3)", "", "| Fundo | Série | Contraste |", "|---|---|---|");
for (const [fundo, cores] of Object.entries(GRAFICOS)) {
  const corDoFundo = FUNDOS[fundo as keyof typeof FUNDOS];
  cores.forEach((cor, posicao) =>
    linhas.push(`| ${fundo} | série ${posicao + 1} (${cor}) | ${avaliar(calcularContraste(cor, corDoFundo), CONTRASTE_MINIMO_DE_GRAFICO)} |`),
  );
}
const faixas = montarCoresDasFaixas(6);
const avaliacao = avaliarEscalaSequencial(faixas, COR_DO_FUNDO_DO_MAPA);
linhas.push(
  "",
  `## Escala do mapa (${faixas.join(", ")}) sobre ${COR_DO_FUNDO_DO_MAPA}`,
  "",
  "| Visão | Ordem das faixas mantida | Menor distância entre vizinhas (OKLab ×100) | Contraste da faixa mais próxima do fundo |",
  "|---|---|---|---|",
);
for (const tipo of TIPOS_DE_VISAO) {
  const resultado = avaliacao[tipo];
  linhas.push(
    `| ${tipo} | ${resultado.ordemMantida ? "sim" : "NÃO"} | ${resultado.menorDistanciaEntreVizinhas.toFixed(1)} | ${resultado.contrasteDaFaixaMaisProximaDoFundo.toFixed(2)} |`,
  );
}
console.log(linhas.join("\n"));
