import { L } from './lingua.js';
import { duracao, numero } from './mundos.js';
import { fotografia } from './voo.js';

const FOTOS = [['venus', 0.95], ['terra', 1], ['netuno', 3.88], ['jupiter', 11.2]];
export const retrato = (raio) => FOTOS.reduce((a, b) => (Math.abs(Math.log(b[1] / raio)) < Math.abs(Math.log(a[1] / raio)) ? b : a))[0];
export async function desfilar(lista) {
  const cena = document.getElementById('desfila'), tela = document.getElementById('desfile'), nome = document.getElementById('ds-nome'), texto = document.getElementById('ds-texto');
  if (matchMedia('(prefers-reduced-motion:reduce)').matches) return;
  const fila = [...lista.map((p, i) => ({ ...p, foto: retrato(p.raio) === 'jupiter' && i % 2 ? 'juno' : retrato(p.raio) })), { nome: L('E a estrela', 'And the star'), raio: 109.2, foto: 'sol-disco' }];
  let x = 0;
  fila.forEach((p, i) => { if (i) x += (fila[i - 1].raio + p.raio) * 1.16; p.x = x; });
  const fotos = Object.fromEntries(await Promise.all([...new Set(fila.map((p) => p.foto))].map(async (n) => [n, await fotografia(n)])));
  cena.style.height = `${fila.length * 46 + 100}vh`; cena.hidden = false;
  const g = tela.getContext('2d'), suave = (v) => v * v * (3 - 2 * v);
  let dito = -1, pedido = 0;
  const quadro = () => {
    pedido = 0;
    const e = Math.min(devicePixelRatio || 1, 2), l = tela.clientWidth, a = tela.clientHeight, r = cena.getBoundingClientRect(), k = Math.min(1, Math.max(0, -r.top / (r.height - innerHeight))) * (fila.length - 1);
    if (r.top > innerHeight || r.bottom < 0) return;
    const i = Math.min(fila.length - 2, Math.floor(k)), s = suave(Math.min(1, Math.max(0, (k - i - 0.2) / 0.6))), de = fila[i], para = fila[i + 1], mira = (p) => (p.raio > 100 ? 92 : p.raio);
    if (tela.width !== Math.round(l * e) || tela.height !== Math.round(a * e)) { tela.width = Math.round(l * e); tela.height = Math.round(a * e); }
    const lado = Math.min(l * 0.36, a * 0.3), escala = lado / Math.exp(Math.log(mira(de)) * (1 - s) + Math.log(mira(para)) * s), centro = de.x + (para.x - de.x) * s;
    g.setTransform(e, 0, 0, e, 0, 0); g.clearRect(0, 0, l, a);
    for (const p of fila) { const R = p.raio * escala, cx = l / 2 + (p.x - centro) * escala; if (cx + R < 0 || cx - R > l || !fotos[p.foto]) continue; const f = fotos[p.foto], h = R * 2 * f.height / f.width; g.drawImage(f, cx - R, a * 0.4 - h / 2, 2 * R, h); }
    const qual = s > 0.5 ? i + 1 : i;
    if (qual !== dito) { dito = qual; const p = fila[qual]; nome.textContent = p.nome; texto.textContent = p.periodo ? L(`${numero(p.raio, 1)} ${p.raio < 1.05 ? 'vez' : 'vezes'} a largura da Terra. Um ano dura ${duracao(p.periodo)}.`, `${numero(p.raio, 1)} times as wide as Earth. A year lasts ${duracao(p.periodo)}.`) : L('O Sol, 109 vezes mais largo que a Terra, na mesma escala.', 'The Sun, 109 times as wide as Earth, to the same scale.'); nome.animate([{ opacity: 0, transform: 'translateY(18px)' }, { opacity: 1, transform: 'none' }], { duration: 450, easing: 'ease-out' }); }
  };
  const pedir = () => { pedido ||= requestAnimationFrame(quadro); };
  addEventListener('scroll', pedir, { passive: true }); addEventListener('resize', pedir); quadro();
}
