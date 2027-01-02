import { verDePerto } from './deperto.js';
import { L, trazer } from './lingua.js';
import { corDaEstrela, numero } from './mundos.js';

const TEMPO = 9000, AU_POR_ANO = 32.6156;
const caixa = document.createElement('dialog');
caixa.className = 'viagem';
caixa.setAttribute('aria-labelledby', 'vg-nome');
caixa.innerHTML = `<canvas aria-hidden="true"></canvas><p id="vg-nome"></p><div class="vg-conta"><strong id="vg-dist"></strong><span id="vg-ano"></span></div><button type="button">${L('Pular', 'Skip')}</button>`;
document.body.append(caixa);
const tela = caixa.querySelector('canvas'), g = tela.getContext('2d'), por = (id) => caixa.querySelector(`#${id}`);
let estrelas = null, pedido = 0, chegar = () => {};
caixa.querySelector('button').onclick = () => chegar();
caixa.onclose = () => cancelAnimationFrame(pedido);
const ponto = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const cruz = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const cor = (c) => (c < 0.1 ? '#b4ceff' : c < 0.6 ? '#fff' : c < 1.1 ? '#ffebc4' : '#ffc48f');

export async function viajar(m) {
  if (matchMedia('(prefers-reduced-motion: reduce)').matches) return verDePerto(m);
  estrelas ??= (await (await trazer('dados/perto.json')).json()).estrelas;
  const R = Math.PI / 180, frente = [Math.cos(m.dec * R) * Math.cos(m.ra * R), Math.cos(m.dec * R) * Math.sin(m.ra * R), Math.sin(m.dec * R)];
  const lado = cruz(frente, [0, 0, 1]), t = Math.hypot(...lado), direita = lado.map((v) => v / t), topo = cruz(direita, frente);
  const astros = [];
  for (let i = 0; i < estrelas.length; i += 5) { const v = estrelas.slice(i, i + 3); astros.push({ x: ponto(v, direita), y: ponto(v, topo), z: ponto(v, frente), m: estrelas[i + 3], cor: cor(estrelas[i + 4]), antes: null }); }
  const ano = new Date().getFullYear(), e = Math.min(devicePixelRatio || 1, 2);
  por('vg-nome').textContent = L(`Viagem até ${m.nome}`, `Journey to ${m.nome}`);
  chegar = () => { chegar = () => {}; caixa.close(); verDePerto(m); };
  caixa.showModal();
  const inicio = performance.now();
  const quadro = (agora) => {
    const l = tela.clientWidth, a = tela.clientHeight, p = Math.min(1, (agora - inicio) / TEMPO), s = p < 0.5 ? 4 * p ** 3 : 1 - (2 - 2 * p) ** 3 / 2, feito = m.anos * s;
    if (tela.width !== Math.round(l * e)) { tela.width = Math.round(l * e); tela.height = Math.round(a * e); }
    g.setTransform(e, 0, 0, e, 0, 0); g.fillStyle = '#030303'; g.fillRect(0, 0, l, a);
    const foco = Math.max(l, a) * 0.62;
    for (const o of astros) {
      const z = o.z - feito;
      if (z < 0.05) { o.antes = null; continue; }
      const x = l / 2 + foco * o.x / z, y = a / 2 - foco * o.y / z;
      if (x < -60 || x > l + 60 || y < -60 || y > a + 60) { o.antes = null; continue; }
      const brilho = o.m + 5 * Math.log10(Math.hypot(o.x, o.y, z) / AU_POR_ANO);
      if (brilho < 7.5) {
        const r = Math.max(0.5, Math.min(8, 5 - 0.62 * brilho));
        g.globalAlpha = Math.max(0.15, Math.min(1, 1.3 - brilho * 0.15));
        if (o.antes && Math.hypot(x - o.antes[0], y - o.antes[1]) > 2) { g.strokeStyle = o.cor; g.lineWidth = r * 1.4; g.lineCap = 'round'; g.beginPath(); g.moveTo(...o.antes); g.lineTo(x, y); g.stroke(); } else { g.fillStyle = o.cor; g.beginPath(); g.arc(x, y, r, 0, 7); g.fill(); }
      }
      o.antes = [x, y];
    }
    const perto = Math.min(Math.min(l, a) * 0.34, 2 + m.raio * 0.5 / Math.max(1e-4, 1 - s) ** 0.62), luz = g.createRadialGradient(l / 2, a / 2, 0, l / 2, a / 2, perto * 3.2), tom = corDaEstrela(m.temp);
    luz.addColorStop(0, '#fff'); luz.addColorStop(0.28, tom); luz.addColorStop(0.34, `${tom}55`); luz.addColorStop(1, `${tom}00`);
    g.globalAlpha = 1; g.fillStyle = luz; g.beginPath(); g.arc(l / 2, a / 2, perto * 3.2, 0, 7); g.fill();
    por('vg-dist').textContent = L(`${numero(feito, feito < 10 ? 1 : 0)} anos-luz da Terra`, `${numero(feito, feito < 10 ? 1 : 0)} light-years from Earth`);
    por('vg-ano').textContent = L(`Quem olhasse para a Terra daqui veria o ano de ${Math.round(ano - feito)}.`, `Anyone looking at Earth from here would see the year ${Math.round(ano - feito)}.`);
    if (p < 1) pedido = requestAnimationFrame(quadro); else chegar();
  };
  pedido = requestAnimationFrame(quadro);
}
