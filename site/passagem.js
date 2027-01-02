import { fotografia } from './voo.js';

const calmo = matchMedia('(prefers-reduced-motion:reduce)').matches;
let sol = null;
export function tingir(foto, cor) {
  const c = document.createElement('canvas'), g = c.getContext('2d');
  c.width = foto.width; c.height = foto.height;
  g.filter = 'grayscale(1) brightness(1.9) contrast(.34)'; g.drawImage(foto, 0, 0); g.filter = 'none';
  g.globalCompositeOperation = 'multiply'; g.fillStyle = cor; g.fillRect(0, 0, c.width, c.height);
  const luz = g.createRadialGradient(c.width / 2, c.height / 2, 0, c.width / 2, c.height / 2, c.width / 2);
  luz.addColorStop(0, 'rgba(255,255,255,.85)'); luz.addColorStop(0.55, 'rgba(255,255,255,.5)'); luz.addColorStop(0.86, 'rgba(255,200,130,.16)'); luz.addColorStop(1, 'rgba(200,90,20,.45)');
  g.globalCompositeOperation = 'source-over'; g.fillStyle = luz; g.fillRect(0, 0, c.width, c.height);
  g.globalCompositeOperation = 'destination-in'; g.drawImage(foto, 0, 0);
  return c;
}
export async function criarPassagem(tela, { pontos, razao, duracao, cor, tempo = 9000 }) {
  sol ??= await fotografia('sol-disco');
  const disco = sol && tingir(sol, cor), g = tela.getContext('2d'), h = pontos.at(-1)[0], fundo = Math.min(...pontos.map((p) => p[1]));
  let inicio = 0, pedido = 0, visto = false, preso = null;
  function quadro(agora) {
    const e = Math.min(devicePixelRatio || 1, 2), l = tela.clientWidth, a = tela.clientHeight, k = preso ?? (calmo ? 0.5 : ((agora - inicio) % (tempo + 1400)) / tempo), p = Math.min(1, Math.max(0, k));
    if (tela.width !== Math.round(l * e) || tela.height !== Math.round(a * e)) { tela.width = Math.round(l * e); tela.height = Math.round(a * e); }
    g.setTransform(e, 0, 0, e, 0, 0); g.clearRect(0, 0, l, a);
    const t = -h + 2 * h * p, ceu = a * 0.66, R = Math.min(l * 0.3, ceu * 0.37), x = l / 2 + t / (duracao / 2) * R * (1 + razao), y = ceu / 2;
    const halo = g.createRadialGradient(l / 2, y, R * 0.9, l / 2, y, ceu / 2);
    halo.addColorStop(0, `${cor}80`); halo.addColorStop(1, `${cor}00`); g.fillStyle = halo; g.fillRect(0, 0, l, ceu);
    if (disco) g.drawImage(disco, l / 2 - R, y - R, 2 * R, 2 * R);
    g.fillStyle = '#020202'; g.beginPath(); g.arc(x, y - R * 0.12, Math.max(2, R * razao), 0, 7); g.fill();
    const r = l < 700 ? 2.4 : 3.6, chao = a - ceu - 30;
    g.fillStyle = '#f3f1ec';
    for (const [q, v] of pontos) { const d = (q + h) / (2 * h); g.globalAlpha = calmo || d <= p ? 1 : 0.16; g.beginPath(); g.arc(d * (l - 2 * r) + r, ceu + 14 + v / fundo * chao, r, 0, 7); g.fill(); }
    g.globalAlpha = 0.5; g.fillRect(p * l, ceu, 1, a - ceu); g.globalAlpha = 1;
    if (visto && !calmo && preso === null) pedido = requestAnimationFrame(quadro);
  }
  new IntersectionObserver(([v]) => { cancelAnimationFrame(pedido); visto = v.isIntersecting; if (visto) { inicio = performance.now(); pedido = requestAnimationFrame(quadro); } }, { threshold: 0.2 }).observe(tela);
  addEventListener('resize', () => requestAnimationFrame(quadro));
  quadro(performance.now());
  return { ir(f) { preso = f; cancelAnimationFrame(pedido); if (f === null) inicio = performance.now(); pedido = requestAnimationFrame(quadro); } };
}
