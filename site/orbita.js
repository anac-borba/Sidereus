import { L } from './lingua.js';
import { tingir } from './passagem.js';
import { fotografia } from './voo.js';

export async function orbitar({ hora, periodo, razao, cor }) {
  const por = (id) => document.getElementById(id), tela = por('orbita'), g = tela.getContext('2d'), calmo = matchMedia('(prefers-reduced-motion:reduce)').matches;
  const foto = await fotografia('sol-disco'), disco = foto && tingir(foto, cor);
  por('proxima').hidden = false;
  let inicio = null, perto = false, pedido = 0;
  const relogio = () => {
    const s = Math.max(0, Math.floor((hora - Date.now()) / 1000)), d = Math.floor(s / 86400), par = (v) => String(v).padStart(2, '0');
    por('px-tempo').textContent = `${d ? `${d} ${d === 1 ? L('dia', 'day') : L('dias', 'days')} ` : ''}${par(Math.floor(s / 3600) % 24)}:${par(Math.floor(s / 60) % 60)}:${par(s % 60)}`;
  };
  const quadro = (agora) => {
    inicio ??= agora;
    const e = Math.min(devicePixelRatio || 1, 2), l = tela.clientWidth, a = tela.clientHeight, f = calmo ? 1 : Math.min(1, (agora - inicio) / 4200), s = 1 - (1 - f) ** 3;
    if (tela.width !== Math.round(l * e) || tela.height !== Math.round(a * e)) { tela.width = Math.round(l * e); tela.height = Math.round(a * e); }
    g.setTransform(e, 0, 0, e, 0, 0); g.clearRect(0, 0, l, a);
    const largo = l > 800, cx = largo ? l * 0.68 : l / 2, cy = largo ? a * 0.5 : a * 0.3, R = Math.min(l * 0.13, a * 0.2), Ox = Math.min(largo ? l * 0.29 : l * 0.43, a * 0.9), Oy = Ox * 0.24;
    const v = Math.PI / 2 - 2 * Math.PI * ((hora - Date.now()) / periodo + (1 - s) * 1.25), x = cx + Math.cos(v) * Ox, y = cy + Math.sin(v) * Oy, r = Math.max(5, R * razao * 1.6), frente = Math.sin(v) > 0;
    const halo = g.createRadialGradient(cx, cy, R * 0.9, cx, cy, R * 2.4); halo.addColorStop(0, `${cor}75`); halo.addColorStop(1, `${cor}00`);
    const arco = (de, ate) => { g.strokeStyle = 'rgba(243,241,236,.3)'; g.lineWidth = 1; g.beginPath(); g.ellipse(cx, cy, Ox, Oy, 0, de, ate); g.stroke(); };
    const planeta = () => { const d = Math.hypot(cx - x, cy - y) || 1, luz = g.createRadialGradient(x + (cx - x) / d * r, y + (cy - y) / d * r, 0, x, y, r * 1.5); luz.addColorStop(0, frente ? '#6b5d50' : cor); luz.addColorStop(1, '#0c0a09'); g.fillStyle = luz; g.beginPath(); g.arc(x, y, r, 0, 7); g.fill(); };
    g.fillStyle = halo; g.fillRect(0, 0, l, a); arco(Math.PI, 2 * Math.PI); if (!frente) planeta();
    if (disco) g.drawImage(disco, cx - R, cy - R, 2 * R, 2 * R);
    arco(0, Math.PI); if (frente) planeta();
    if (perto && !calmo) pedido = requestAnimationFrame(quadro);
  };
  relogio(); setInterval(relogio, 1000);
  new IntersectionObserver(([q]) => { perto = q.isIntersecting; cancelAnimationFrame(pedido); if (perto) pedido = requestAnimationFrame(quadro); }, { threshold: 0.15 }).observe(tela);
  addEventListener('resize', () => requestAnimationFrame(quadro));
}
