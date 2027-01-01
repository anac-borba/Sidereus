const lista = [
  { nome: 'TOI-700 d', temp: '3.460 K', ano: '37 dias', queda: '0,05%', razao: 0.0233, fundo: '#f0642f', estrela: '#ffb585' },
  { nome: 'Pi Mensae c', temp: '5.870 K', ano: '6 dias', queda: '0,03%', razao: 0.0171, fundo: '#f3bd1d', estrela: '#fff1bd' },
  { nome: 'KELT-9 b', temp: '10.170 K', ano: '1 dia e meio', queda: '0,7%', razao: 0.0823, fundo: '#7ea5ff', estrela: '#dbe7ff' },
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
  por('pagina').style.backgroundColor = e.fundo;
  por('pagina').style.setProperty('--estrela', e.estrela);
  const lado = `${Math.round(1180 * e.razao)}px`;
  por('planeta').style.width = lado; por('planeta').style.height = lado;
  for (const c of ['nome', 'temp', 'ano', 'queda']) por(c).textContent = e[c];
  botoes.forEach((b, k) => b.setAttribute('aria-pressed', k === i));
}
escolher(0);
