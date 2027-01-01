export const en = document.documentElement.lang === 'en';
export const L = (pt, ingles) => (en ? ingles : pt);
export const local = L('pt-BR', 'en-US');
export const trazer = (caminho) => fetch(new URL(caminho, import.meta.url));
export const TESTES = {
  sinal: 'Is the dip stronger than the noise?',
  destaque: 'Does the period stand out from all others tested?',
  repeticao: 'Was the dip seen at least three times?',
  pares_impares: 'Are all the dips equally deep?',
  segunda_queda: 'Is there no second dip elsewhere in the orbit?',
  forma: 'Is the bottom of the dip flat, not V-shaped?',
  deslocamento: 'Does the light stay in place during the dip?',
  tamanho: 'Is the object small enough to be a planet?',
};
export const pergunta = (t) => L(t.pergunta, TESTES[t.nome] ?? t.pergunta);
