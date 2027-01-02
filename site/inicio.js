import { L } from './lingua.js';

const lista = [
  { nome: 'TOI-700 d', temp: L('3.460 K', '3,460 K'), ano: L('37 dias', '37 days'), queda: L('0,07%', '0.07%'), razao: 0.0255, fundo: '#f0642f', estrela: '#ffb585' },
  { nome: 'Pi Mensae c', temp: L('6.000 K', '6,000 K'), ano: L('6 dias', '6 days'), queda: L('0,03%', '0.03%'), razao: 0.0162, fundo: '#f3bd1d', estrela: '#fff1bd' },
  { nome: 'KELT-9 b', temp: L('9.270 K', '9,270 K'), ano: L('1 dia e meio', '1.5 days'), queda: L('0,7%', '0.7%'), razao: 0.0822, fundo: '#7ea5ff', estrela: '#dbe7ff' },
];
const por = (id) => document.getElementById(id);
const botoes = lista.map((e, i) => {
  const b = document.createElement('button');
  b.type = 'button'; b.textContent = e.nome; b.style.background = e.estrela; b.onclick = () => escolher(i);
  por('trocar').append(b);
  return b;
});
function escolher(i) {
  const e = lista[i];
  por('pagina').style.setProperty('--fundo-estrela', e.fundo);
  por('pagina').style.setProperty('--estrela', e.estrela);
  const lado = `${Math.round(1180 * e.razao)}px`;
  por('planeta').style.width = lado; por('planeta').style.height = lado;
  for (const c of ['nome', 'temp', 'ano', 'queda']) por(c).textContent = e[c];
  botoes.forEach((b, k) => b.setAttribute('aria-pressed', k === i));
}
escolher(0);
