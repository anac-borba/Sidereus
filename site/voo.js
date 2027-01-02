import { criarCeu } from './ceufoto.js';
import { trazer } from './lingua.js';
import { corDaEstrela } from './mundos.js';

const AU_POR_ANO = 32.6156, R = Math.PI / 180;
const ponto = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const cruz = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const cor = (c) => (c < 0.1 ? '#b4ceff' : c < 0.6 ? '#fff' : c < 1.1 ? '#ffebc4' : '#ffc48f');
const prende = (v) => Math.min(1, Math.max(0, v));
const ritmo = (p) => { const q = prende((p - 0.1) / 0.9); return q < 0.5 ? 4 * q ** 3 : 1 - (2 - 2 * q) ** 3 / 2; };
let estrelas = null, terra = null;

export const fotografia = (nome) => new Promise((feito) => { const i = new Image(); i.onload = () => feito(i); i.onerror = () => feito(null); i.src = new URL(`fotos/${nome}.webp`, import.meta.url).href; });
export async function criarVoo(tela, fundo, m) {
  const g = tela.getContext('2d'), ceu = fundo.ceu ??= criarCeu(fundo);
  [estrelas, terra] = await Promise.all([estrelas ?? trazer('dados/perto.json').then((r) => r.json()).then((d) => d.estrelas), terra ?? fotografia('terra'), ceu.pronto]);
  const frente = [Math.cos(m.dec * R) * Math.cos(m.ra * R), Math.cos(m.dec * R) * Math.sin(m.ra * R), Math.sin(m.dec * R)];
  const lado = cruz(frente, [0, 0, 1]), t = Math.hypot(...lado), direita = lado.map((v) => v / t), topo = cruz(direita, frente), astros = [];
  for (let i = 0; i < estrelas.length; i += 5) { const v = estrelas.slice(i, i + 3); astros.push({ x: ponto(v, direita), y: ponto(v, topo), z: ponto(v, frente), m: estrelas[i + 3], cor: cor(estrelas[i + 4]) }); }
  return (p, relogio = 0) => {
    const e = Math.min(devicePixelRatio || 1, 2), l = tela.clientWidth, a = tela.clientHeight, s = ritmo(p), feito = m.anos * s, antes = m.anos * ritmo(Math.max(0, p - 0.006));
    if (tela.width !== Math.round(l * e) || tela.height !== Math.round(a * e)) { tela.width = Math.round(l * e); tela.height = Math.round(a * e); }
    const foco = Math.max(l, a) * 0.62;
    ceu.pintar({ frente, direita, topo, escala: foco, forca: 0.95 - 0.5 * prende(s * 6) + 0.25 * prende((s - 0.8) * 5) });
    g.setTransform(e, 0, 0, e, 0, 0); g.clearRect(0, 0, l, a); g.lineCap = 'round';
    for (const o of astros) {
      const z = o.z - feito;
      if (z < 0.05) continue;
      const x = l / 2 + foco * o.x / z, y = a / 2 - foco * o.y / z;
      if (x < -60 || x > l + 60 || y < -60 || y > a + 60) continue;
      const brilho = o.m + 5 * Math.log10(Math.hypot(o.x, o.y, z) / AU_POR_ANO);
      if (brilho > 7.5) continue;
      const r = Math.max(0.5, Math.min(7, 5 - 0.62 * brilho)), w = o.z - antes, x0 = l / 2 + foco * o.x / w, y0 = a / 2 - foco * o.y / w;
      g.globalAlpha = Math.max(0.15, Math.min(1, 1.3 - brilho * 0.15)) * prende(s * 400);
      if (Math.hypot(x - x0, y - y0) > 2) { g.strokeStyle = o.cor; g.lineWidth = r * 1.3; g.beginPath(); g.moveTo(x0, y0); g.lineTo(x, y); g.stroke(); } else { g.fillStyle = o.cor; g.beginPath(); g.arc(x, y, r, 0, 7); g.fill(); }
    }
    g.globalAlpha = 1;
    const perto = Math.min(Math.min(l, a) * 0.2, 2 + m.raio * 0.5 / Math.max(1e-4, 1 - s) ** 0.62), brilhar = perto * 3.2, luz = g.createRadialGradient(l / 2, a / 2, 0, l / 2, a / 2, brilhar), tom = corDaEstrela(m.temp);
    luz.addColorStop(0, '#fff'); luz.addColorStop(0.24, tom); luz.addColorStop(0.33, `${tom}60`); luz.addColorStop(0.6, `${tom}18`); luz.addColorStop(1, `${tom}00`);
    const chegou = prende((p - 0.94) / 0.06), plano = Math.min(l * 0.42, a * 0.62) / Math.max(...m.planetas.map((x) => x.eixo));
    const mundos = chegou ? m.planetas.map((x, i) => { const v = i * 2.4 + 0.6 + relogio / 9000 * (Math.min(...m.planetas.map((q) => q.periodo ?? 1)) / (x.periodo ?? 1)) * 6.283; return { x: l / 2 + Math.cos(v) * x.eixo * plano, y: a / 2 + Math.sin(v) * x.eixo * plano * 0.3, r: 3 + Math.sqrt(x.raio ?? 11) * 2.2, atras: Math.sin(v) < 0, letra: x.letra, raio: x.eixo * plano }; }) : [];
    g.lineWidth = 1;
    for (const o of mundos) { g.strokeStyle = `rgba(255,255,255,${0.28 * chegou})`; g.beginPath(); g.ellipse(l / 2, a / 2, o.raio, o.raio * 0.3, 0, 0, 7); g.stroke(); }
    const planeta = (o) => { const s2 = g.createRadialGradient(o.x + (l / 2 - o.x) / o.raio * o.r * 0.6, o.y + (a / 2 - o.y) / o.raio * o.r * 0.6, 0, o.x, o.y, o.r); s2.addColorStop(0, tom); s2.addColorStop(1, '#14110f'); g.globalAlpha = chegou; g.fillStyle = s2; g.beginPath(); g.arc(o.x, o.y, o.r, 0, 7); g.fill(); g.globalAlpha = 1; };
    mundos.filter((o) => o.atras).forEach(planeta);
    g.fillStyle = luz; g.beginPath(); g.arc(l / 2, a / 2, brilhar, 0, 7); g.fill();
    mundos.filter((o) => !o.atras).forEach(planeta);
    const saida = prende(p / 0.16);
    if (terra && saida < 1) { const k = 1 + saida ** 2 * 1.5, w = Math.max(l, a) * 1.05 * k, y = a * (0.56 + 1.25 * saida ** 1.7); g.drawImage(terra, l / 2 - w / 2, y, w, w); }
    return feito;
  };
}
