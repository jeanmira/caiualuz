/**
 * Ritmo do movimento do site. Com movimento reduzido, toda duração vira zero:
 * as mudanças de estado continuam acontecendo (o mapa ainda troca de passo),
 * mas aparecem direto no estado final, sem nada se mover na tela.
 */

/** Teto de duração das transições de interface, em segundos. */
export const DURACAO_DE_TRANSICAO = 0.3;

export interface Ritmo {
  movimentoPermitido: boolean;
  /** Converte uma duração em segundos na duração que vale agora. */
  duracao(segundos: number): number;
}

export function criarRitmo(movimentoPermitido: boolean): Ritmo {
  return {
    movimentoPermitido,
    duracao: (segundos) => (movimentoPermitido ? segundos : 0),
  };
}

/** Condições do gsap.matchMedia(): o movimento depende da preferência da pessoa. */
export const CONDICOES_DE_MOVIMENTO = {
  movimentoPermitido: "(prefers-reduced-motion: no-preference)",
  movimentoReduzido: "(prefers-reduced-motion: reduce)",
};
