import { lerFits, simular } from './luz.js';
import { en, L } from './lingua.js';
import { duracao, numero, tom } from './mundos.js';
import { criarPassagem } from './passagem.js';
const por = (id) => document.getElementById(id);
const estrelas = [
  { nome: L('Estrela simulada 1', 'Simulated star 1'), periodo: 3.7, razao: 0.045, semente: 11 },
  { nome: L('Estrela simulada 2', 'Simulated star 2'), periodo: 1.274, razao: 0.031, semente: 23 },
  { nome: L('Estrela simulada 3', 'Simulated star 3'), periodo: 8.36, razao: 0.04, semente: 37 },
  { nome: L('Estrela simulada 4', 'Simulated star 4'), periodo: 5, razao: 0, semente: 41 },
];
let curva, resultado = null, trabalho = null, raio = 1, simulada = true;

function medida(id) {
  const c = por(id);
  c.dataset.base ??= c.getAttribute('height');
  const a = Number(c.dataset.base), e = devicePixelRatio || 1, l = c.clientWidth;
  c.width = l * e; c.height = a * e; c.style.height = `${a}px`;
  const g = c.getContext('2d');
  g.scale(e, e); g.font = '15px Hanken, sans-serif';
  return { g, l, a };
}
const fase = (t, a) => ((t - a.t0 + a.periodo / 2) % a.periodo + a.periodo) % a.periodo - a.periodo / 2;
function limites(v) { const o = Float64Array.from(v).sort(); return [o[Math.floor(o.length * 0.002)], o[Math.floor(o.length * 0.998)]]; }

function desenharLuz() {
  const { g, l, a } = medida('luz'), { tempo, fluxo } = curva, achado = resultado?.achado;
  const [b, t] = limites(fluxo), t0 = tempo[0], t1 = tempo.at(-1), passo = Math.max(1, Math.floor(tempo.length / 9000));
  const x = (v) => (v - t0) / (t1 - t0) * l, y = (v) => 16 + (1 - (v - b) / (t - b)) * (a - 56);
  if (achado) { g.fillStyle = tom('faixa'); for (let k = Math.ceil((t0 - achado.t0) / achado.periodo); achado.t0 + k * achado.periodo < t1; k++) { const m = Math.max(achado.duracao, (t1 - t0) * 0.004); g.fillRect(x(achado.t0 + k * achado.periodo - m), 0, x(t0 + 2 * m), a - 28); } }
  for (let i = 0; i < tempo.length; i += passo) {
    const no = achado && Math.abs(fase(tempo[i], achado)) < achado.duracao / 2;
    g.fillStyle = no ? tom('destaque') : tom('tinta'); const r = no ? 3 : 1.6;
    g.fillRect(x(tempo[i]), y(fluxo[i]), r, r);
  }
  g.fillStyle = tom('tinta'); g.fillText(L('dia 0', 'day 0'), 0, a - 6); g.textAlign = 'right'; g.fillText(`${L('dia', 'day')} ${numero(t1 - t0)}`, l, a - 6);
}
function desenharDetalhes() {
  const { achado, espectro, limpa } = resultado;
  { const { g, l, a } = medida('espectro'), { periodos, forca } = espectro, m = Math.max(...forca, 9);
    const x = (p) => Math.log(p / 0.5) / Math.log(periodos[0] / 0.5) * l, colunas = new Float32Array(Math.ceil(l) + 1);
    periodos.forEach((p, i) => { const c = Math.round(x(p)); colunas[c] = Math.max(colunas[c], forca[i]); });
    g.fillStyle = tom('tinta'); colunas.forEach((v, c) => g.fillRect(c, a - 28 - v / m * (a - 52), 1.2, v / m * (a - 52)));
    if (achado) { g.fillStyle = tom('destaque'); const c = x(achado.periodo); g.fillRect(c - 2, 14, 4, a - 42); g.textAlign = c > l / 2 ? 'right' : 'left'; g.font = '600 16px Hanken, sans-serif'; g.fillText(duracao(achado.periodo), c + (c > l / 2 ? -10 : 10), 28); }
    g.font = '15px Hanken, sans-serif'; g.fillStyle = tom('tinta'); g.textAlign = 'left'; g.fillText(L('12 horas', '12 hours'), 0, a - 6); g.textAlign = 'right'; g.fillText(duracao(periodos[0]), l, a - 6); }
  if (!achado) return;
  const { g, l, a } = medida('dobra'), faixa = Math.min(achado.duracao * 2.5, achado.periodo / 2), d = achado.queda;
  const y = (v) => 24 + (1 - v) / d * (a - 110) + 22, soma = new Float64Array(60), conta = new Float64Array(60);
  g.fillStyle = tom('apagado');
  limpa.tempo.forEach((t, i) => { const f = fase(t, achado); if (Math.abs(f) > faixa) return; const p = (f + faixa) / (2 * faixa); g.fillRect(p * l, y(limpa.fluxo[i]), 2, 2); const k = Math.min(59, Math.floor(p * 60)); soma[k] += limpa.fluxo[i]; conta[k]++; });
  g.fillStyle = tom('destaque'); soma.forEach((s, k) => { if (conta[k]) { g.beginPath(); g.arc((k + 0.5) / 60 * l, y(s / conta[k]), 4, 0, 7); g.fill(); } });
  g.fillStyle = tom('tinta'); g.fillText(`${numero(-faixa * 24, 1)} h`, 0, a - 6); g.textAlign = 'right'; g.fillText(`${numero(faixa * 24, 1)} h`, l, a - 6);
}
function encenar(a) {
  const velha = por('passagem'), nova = velha.cloneNode(), faixa = Math.min(a.duracao * 2, a.periodo / 2), n = 70, soma = new Float64Array(n), conta = new Float64Array(n), { limpa } = resultado;
  limpa.tempo.forEach((t, i) => { const f = fase(t, a), k = Math.floor((f + faixa) / (2 * faixa) * n); if (k >= 0 && k < n) { soma[k] += limpa.fluxo[i]; conta[k]++; } });
  const pontos = [...soma].map((v, k) => [((k + 0.5) / n * 2 - 1) * faixa * 24, (v / conta[k] - 1) * 1e6]).filter((p) => Number.isFinite(p[1]));
  velha.replaceWith(nova); por('cena').hidden = false;
  criarPassagem(nova, { pontos, razao: Math.sqrt(a.queda), duracao: a.duracao * 24, cor: '#ffd9a0', tempo: 6500 });
  por('cena').scrollIntoView({ behavior: matchMedia('(prefers-reduced-motion:reduce)').matches ? 'auto' : 'smooth', block: 'center' });
}
function mostrar() {
  desenharLuz();
  const a = resultado?.achado;
  for (const id of ['detalhes', 'ressalva']) por(id).hidden = !resultado;
  por('achado').hidden = !a;
  if (!a) por('cena').hidden = true;
  por('dobra').parentElement.hidden = !a;
  if (!resultado) return;
  desenharDetalhes();
  por('titulo').textContent = a ? `${L('A luz cai a cada', 'The light dips every')} ${duracao(a.periodo)}.` : L('Nenhum sinal de planeta aqui.', 'No sign of a planet here.');
  por('aviso').textContent = a ? '' : L('Nenhuma queda se repete com força suficiente. A maioria das estrelas termina assim.', 'No dip repeats strongly enough. Most stars end up like this.');
  if (a) por('achado').innerHTML = [[L('Período', 'Period'), `${numero(a.periodo, 3)} ${L('dias', 'days')}`], [L('A luz cai', 'The light dips'), `${numero(a.queda * 100, 3)}%`], [L('Tamanho', 'Size'), `${numero(Math.sqrt(a.queda) * raio / 0.0091577, 1)} ${L('Terras', 'Earths')}`], [L('Quedas vistas', 'Dips seen'), numero(a.quedas)], [L('Força do sinal', 'Signal strength'), `${numero(a.forca)} ${L('vezes o ruído', 'times the noise')}`]].map(([t, d]) => `<div><dt>${t}</dt><dd>${d}</dd></div>`).join('');
}
function abrir(nova, origem, r) {
  trabalho?.terminate(); trabalho = null;
  curva = nova; resultado = null; raio = r ?? 1;
  por('procurar').disabled = false; por('procurar').textContent = L('Procurar', 'Search'); por('aviso').textContent = '';
  por('titulo').textContent = L('Encontre um planeta.', 'Find a planet.');
  por('origem').textContent = origem;
  mostrar();
}
function escolher() {
  const e = estrelas[por('estrela').value]; simulada = true;
  abrir(simular(e), L('Luz criada por computador, com o mesmo formato e ruído de um mês do TESS. Para uma estrela real, abra um arquivo de curva de luz (lc.fits) do telescópio.', 'Computer-generated light, with the same format and noise as one month of TESS data. For a real star, open a light curve file (lc.fits) from the telescope.'));
}
estrelas.forEach((e, i) => por('estrela').add(new Option(e.nome, i)));
por('estrela').onchange = escolher;
por('procurar').onclick = () => {
  por('procurar').disabled = true;
  trabalho = new Worker(new URL('trabalho.js', import.meta.url), { type: 'module' });
  trabalho.onmessage = ({ data }) => {
    if (data.parte !== undefined) { por('procurar').textContent = data.parte === 1 ? L('Conferindo', 'Checking') : `${L('Procurando', 'Searching')}, ${Math.floor(data.parte * 100)}%`; return; }
    resultado = data; trabalho.terminate(); trabalho = null;
    por('procurar').disabled = false; por('procurar').textContent = L('Procurar', 'Search'); mostrar();
    if (data.achado) encenar(data.achado);
  };
  trabalho.onerror = () => { por('procurar').disabled = false; por('procurar').textContent = L('Procurar', 'Search'); por('aviso').textContent = L('A busca parou. Tente de novo.', 'The search stopped. Try again.'); };
  trabalho.postMessage(curva);
};
por('arquivo').onchange = async ({ target }) => {
  const [arquivo] = target.files;
  if (!arquivo) return;
  try { const c = lerFits(await arquivo.arrayBuffer()); simulada = false; abrir(c, L(`TIC ${c.tic}, setor ${c.setor}. O arquivo não sai do seu computador.${c.raio ? '' : ' O tamanho da estrela não está no arquivo, então usamos o do Sol.'}`, `TIC ${c.tic}, sector ${c.setor}. The file never leaves your computer.${c.raio ? '' : ' The file has no stellar size, so we used the Sun’s.'}`), c.raio); }
  catch (erro) { por('aviso').textContent = en ? 'This file could not be read as a TESS light curve.' : `Não consegui ler este arquivo: ${erro.message}.`; }
  target.value = '';
};
addEventListener('resize', () => { if (curva) mostrar(); });
document.fonts.ready.then(escolher);
