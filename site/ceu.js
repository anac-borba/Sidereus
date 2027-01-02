import { criarCeu } from './ceufoto.js';
import { verDePerto } from './deperto.js';
import { en, L, local, trazer } from './lingua.js';
import { lugarGuardado, mudarLugar } from './lugar.js';
import { corDaEstrela, duracao, fotografados, mundos as comTransito, numero } from './mundos.js';
import { viajar } from './viagem.js';

const mundos = [...comTransito, ...fotografados];
const por = (id) => document.getElementById(id), R = Math.PI / 180;
const dados = await (await trazer('dados/ceu.json')).json();
let lugar = lugarGuardado(), LAT = lugar.lat * R, LON = lugar.lon;
const tela = por('ceu'), g = tela.getContext('2d');
const camada = { linhas: false, zona: false, chao: false }, foto = criarCeu(por('foto-ceu')), calmo = matchMedia('(prefers-reduced-motion: reduce)').matches;
const vetor = (ra, dec) => [Math.cos(dec * R) * Math.cos(ra * R), Math.cos(dec * R) * Math.sin(ra * R), Math.sin(dec * R)];
const estrelas = [];
for (let i = 0; i < dados.estrelas.length; i += 4) { const [ra, dec, m, b] = dados.estrelas.slice(i, i + 4); estrelas.push({ v: vetor(ra, dec), m, cor: b < 0.1 ? '#b4ceff' : b < 0.6 ? '#fff' : b < 1.1 ? '#ffebc4' : '#ffc48f' }); }
const PT = { Sirius: 'Sírius', Arcturus: 'Arcturo', 'Rigil Kentaurus': 'Alfa Centauri', Procyon: 'Prócion', Betelgeuse: 'Betelgeuse', Spica: 'Espiga', Antares: 'Antares', Hadar: 'Hadar' };
const nomes = dados.nomes.map(([n, ra, dec]) => ({ nome: en ? n : PT[n] ?? n, ra, dec, v: vetor(ra, dec) }));
const lista = (l) => l.map((s) => s.map(([ra, dec]) => vetor(ra, dec)));
const linhas = lista(dados.linhas), constelacoes = dados.constelacoes.map(([n, ra, dec]) => ({ n, v: vetor(ra, dec) }));
const zona = Array.from({ length: 73 }, (_, i) => {
  const d0 = -66.56 * R, r = 12 * R, t = i * 5 * R, de = Math.asin(Math.sin(d0) * Math.cos(r) + Math.cos(d0) * Math.sin(r) * Math.cos(t));
  return vetor(90 + Math.atan2(Math.sin(t) * Math.sin(r) * Math.cos(d0), Math.cos(r) - Math.sin(d0) * Math.sin(de)) / R, de / R);
});
for (const m of mundos) m.v = vetor(m.ra, m.dec);
let base = Date.now(), minutos = 0, aoVivo = true, olhar = { alt: 40 * R, az: 180 * R }, campo = 90, escolhida = mundos[0], larg = 0, alto = 0, M, E, voo = null, marcado = false, parado = calmo, meio = 0;
const instante = () => (aoVivo ? Date.now() : base) + minutos * 60000;

function girar() {
  const dj = instante() / 86400000 + 2440587.5, lst = (((280.46061837 + 360.98564736629 * (dj - 2451545) + LON) % 360) + 360) % 360 * R;
  const cl = Math.cos(lst), sl = Math.sin(lst), sf = Math.sin(LAT), cf = Math.cos(LAT);
  const norte = [-sf * cl, -sf * sl, cf], leste = [-sl, cl, 0], cima = [cf * cl, cf * sl, sf];
  const ca = Math.cos(olhar.alt), sa = Math.sin(olhar.alt), cz = Math.cos(olhar.az), sz = Math.sin(olhar.az);
  const mistura = (a, b, c) => [0, 1, 2].map((i) => a * norte[i] + b * leste[i] + c * cima[i]);
  M = { frente: mistura(ca * cz, ca * sz, sa), direita: mistura(-sz, cz, 0), topo: mistura(-sa * cz, -sa * sz, ca), norte, leste, cima };
  E = Math.max(larg, alto) / 2 / (2 * Math.tan(campo * R / 4));
}
const ponto = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
function proj(v) { const c = ponto(v, M.frente); if (c < -0.5) return null; const k = 2 * E / (1 + c); return [meio + k * ponto(v, M.direita), alto / 2 - k * ponto(v, M.topo)]; }
const visivel = (p, m = 20) => p && p[0] > -m && p[0] < larg + m && p[1] > -m && p[1] < alto + m;
const altura = (v) => Math.asin(Math.max(-1, Math.min(1, ponto(v, M.cima)))) / R;
function tracar(pontos) { let on = false, ant; for (const v of pontos) { const p = proj(v); if (!p || (ant && Math.hypot(p[0] - ant[0], p[1] - ant[1]) > larg)) { on = false; ant = p; continue; } if (on) g.lineTo(...p); else g.moveTo(...p); on = true; ant = p; } }
let ocupado = [];
function texto(t, x, y, cor, fonte, lado = 'left') {
  g.font = fonte; g.textAlign = lado;
  const w = g.measureText(t).width, x0 = lado === 'center' ? x - w / 2 : x, c = [x0 - 4, y - 15, x0 + w + 4, y + 5];
  if (c[2] > larg || ocupado.some((o) => c[0] < o[2] && c[2] > o[0] && c[1] < o[3] && c[3] > o[1])) return;
  ocupado.push(c); g.lineWidth = 4; g.strokeStyle = '#030303'; g.strokeText(t, x, y); g.fillStyle = cor; g.fillText(t, x, y);
}

function pintar() {
  marcado = false; ocupado = []; girar(); foto.pintar({ ...M, escala: E, centro: meio, forca: camada.linhas ? 0.72 : 1 }); const acima = (v) => !camada.chao || ponto(v, M.cima) > 0; g.clearRect(0, 0, larg, alto); g.lineJoin = 'round';
  if (camada.linhas) { g.strokeStyle = 'rgba(243,241,236,.34)'; g.lineWidth = 1; g.beginPath(); linhas.forEach(tracar); g.stroke(); }
  if (camada.zona) { g.beginPath(); tracar(zona); g.fillStyle = 'rgba(231,168,118,.08)'; g.fill(); g.strokeStyle = '#e7a876'; g.lineWidth = 1.5; g.setLineDash([7, 6]); g.stroke(); g.setLineDash([]); }
  const limite = 7 - Math.log2(campo / 20) * 0.45, zoom = Math.min(1.7, (90 / campo) ** 0.25);
  for (const e of estrelas) {
    if (e.m > limite) break;
    const p = proj(e.v); if (!visivel(p)) continue;
    const r = Math.max(0.45, (2.9 - 0.5 * e.m) * zoom);
    g.globalAlpha = Math.min(1, 1.35 - e.m * 0.13); g.fillStyle = e.cor; g.beginPath(); g.arc(p[0], p[1], r, 0, 7); g.fill();
  }
  g.globalAlpha = 1;
  if (camada.chao) {
    const borda = []; for (let a = -120; a <= 120; a += 3) { const z = olhar.az + a * R, v = [0, 1, 2].map((i) => Math.cos(z) * M.norte[i] + Math.sin(z) * M.leste[i]), p = proj(v); if (p) borda.push(p); }
    if (borda.length > 1) {
      g.beginPath(); borda.forEach((p, i) => (i ? g.lineTo(...p) : g.moveTo(...p)));
      const u = borda.at(-1), q = borda[0]; g.lineTo(u[0] + larg, u[1] + 4 * alto); g.lineTo(q[0] - larg, q[1] + 4 * alto); g.closePath();
      g.fillStyle = 'rgba(4,4,4,.86)'; g.fill(); g.beginPath(); borda.forEach((p, i) => (i ? g.lineTo(...p) : g.moveTo(...p))); g.strokeStyle = 'rgba(243,241,236,.45)'; g.lineWidth = 1; g.stroke();
      for (let a = 0; a < 360; a += 15) { const v = [0, 1, 2].map((i) => Math.cos(a * R) * M.norte[i] + Math.sin(a * R) * M.leste[i]), p = proj(v); if (!visivel(p, -24)) continue; const n = { 0: L('Norte', 'North'), 90: L('Leste', 'East'), 180: L('Sul', 'South'), 270: L('Oeste', 'West') }[a]; g.fillStyle = '#dcd9d3'; g.font = `${n ? 750 : 500} 14px Hanken`; g.textAlign = 'center'; g.fillText(n ?? `${a}°`, p[0], p[1] + 24); }
    }
  }
  for (const m of [escolhida, ...mundos.filter((x) => x !== escolhida)]) {
    const p = proj(m.v); if (!visivel(p)) continue; const e = m === escolhida;
    const onda = calmo ? 0.4 : (performance.now() / 2600 + m.ra / 90) % 1, r = e ? 15 : 8;
    g.lineWidth = e ? 2 : 1.4; g.strokeStyle = '#f3f1ec'; g.beginPath(); g.arc(p[0], p[1], r, 0, 7); g.stroke();
    g.globalAlpha = 1 - onda; g.beginPath(); g.arc(p[0], p[1], r + onda * (e ? 30 : 14), 0, 7); g.stroke(); g.globalAlpha = 1;
    texto(m.nome, p[0] + r + 11, p[1] + 6, '#fff', e ? '600 22px Hanken' : '600 15px Hanken');
  }
  for (const n of nomes) { const p = proj(n.v); if (visivel(p, -10) && acima(n.v)) texto(n.nome, p[0] + 10, p[1] + 5, 'rgba(243,241,236,.82)', '500 14px Hanken'); }
  if (camada.linhas) for (const c of constelacoes) { const p = proj(c.v); if (visivel(p, -30) && acima(c.v)) texto(c.n.toUpperCase(), p[0], p[1], 'rgba(243,241,236,.5)', '500 12px Hanken', 'center'); }
  por('relogio').textContent = new Date(instante()).toLocaleString(local, lugar.fuso ? { timeZone: lugar.fuso } : {});
  por('campo').textContent = `${L('Campo de', 'Field of')} ${numero(campo)}°`;
  const h = altura(escolhida.v), d = por('altura'); if (d) d.textContent = h > 0 ? `${numero(h)}° ${L('acima do horizonte', 'above the horizon')}` : L('Abaixo do horizonte', 'Below the horizon');
}
const pedir = () => { if (!marcado) { marcado = true; requestAnimationFrame(pintar); } };
const sexagesimal = (v, u) => { const t = Math.round(Math.abs(v) * 60); return `${v < 0 ? '−' : ''}${String(Math.floor(t / 60)).padStart(2, '0')}${u[0]} ${String(t % 60).padStart(2, '0')}${u[1]}`; };
const linha = ([a, b, id]) => `<div><dt>${a}</dt><dd${id ? ` id="${id}"` : ''}>${b}</dd></div>`;
function onde(v) { const n = ponto(v, M.norte), l = ponto(v, M.leste); return { alt: altura(v) * R, az: Math.atan2(l, n) }; }
function voar(v) {
  girar(); const para = onde(v), de = { ...olhar }, dz = Math.atan2(Math.sin(para.az - de.az), Math.cos(para.az - de.az)), inicio = performance.now(), tempo = calmo ? 1 : 1700, campo0 = campo, abre = Math.min(40, Math.hypot(dz, para.alt - de.alt) / R * 0.5);
  parado = true;
  if (para.alt < 0 && camada.chao) { camada.chao = false; document.querySelector('[data-camada=chao]').setAttribute('aria-pressed', false); }
  cancelAnimationFrame(voo);
  const passo = (t) => { const f = Math.min(1, (t - inicio) / tempo), e = f < 0.5 ? 2 * f * f : 1 - 2 * (1 - f) ** 2; olhar = { alt: de.alt + (para.alt - de.alt) * e, az: de.az + dz * e }; campo = Math.min(150, campo0 + (Math.min(campo0, 75) - campo0) * e + Math.sin(Math.PI * f) * abre); pintar(); if (f < 1) voo = requestAnimationFrame(passo); };
  voo = requestAnimationFrame(passo);
}
function escolher(m, mover = true) {
  escolhida = m; girar(); const n = m.planetas.length;
  por('nome').textContent = m.nome; por('resumo').textContent = !m.planetas[0].periodo ? L('Um planeta que já foi fotografado', 'One planet that has been photographed') : n === 1 ? L('Um planeta que passa na frente dela', 'One planet crosses in front of it') : L(`${['', '', 'Dois', 'Três', 'Quatro'][n]} planetas passam na frente dela`, `${['', '', 'Two', 'Three', 'Four'][n]} planets cross in front of it`);
  por('ficha').innerHTML = [[L('Ascensão reta', 'Right ascension'), sexagesimal(m.ra / 15, ['h', 'm'])], [L('Declinação', 'Declination'), sexagesimal(m.dec, ['°', '′'])], [lugar.fuso ? L(`Agora em ${lugar.nome}`, `Now in ${lugar.nome}`) : L('Agora, de onde você está', 'Now, from where you are'), '', 'altura'], [L('Temperatura', 'Temperature'), `${numero(m.temp)} K`], [L('Tamanho', 'Size'), `${numero(m.raio, 2)} ${L('do Sol', 'of the Sun')}`], [L('Distância', 'Distance'), `${numero(m.anos)} ${L('anos-luz', 'light-years')}`]].map(linha).join('');
  por('planetas').innerHTML = m.planetas.map((p) => linha([`${m.nome} ${p.letra}`, p.periodo ? `${duracao(p.periodo)}, ${numero(p.raio, 1)} ${L('Terras', 'Earths')}` : L('Gigante de gás', 'Gas giant')])).join('');
  por('fonte').textContent = L('Céu: foto de ESO/S. Brunier, CC BY 4.0, adaptada. Medidas: NASA Exoplanet Archive. Estrelas: d3-celestial e HYG.', 'Sky: photo by ESO/S. Brunier, CC BY 4.0, adapted. Measurements: NASA Exoplanet Archive. Stars: d3-celestial and HYG.');
  history.replaceState(null, '', `#${encodeURIComponent(m.nome)}`);
  por('nome').dispatchEvent(new Event('mudou'));
  if (mover) voar(m.v); else pedir();
}
const sis = por('sistema'), s = sis.getContext('2d');
function sistema(t) {
  const e = devicePixelRatio || 1, w = sis.clientWidth, h = 250;
  if (sis.width !== Math.round(w * e)) { sis.width = Math.round(w * e); sis.height = h * e; sis.style.height = `${h}px`; }
  s.setTransform(e, 0, 0, e, 0, 0); s.clearRect(0, 0, w, h);
  const maior = Math.max(...escolhida.planetas.map((p) => p.eixo)), k = Math.min(w / 2 - 26, 190) / maior;
  const estrela = Math.max(4, escolhida.raio * 0.00465 * k), rapido = Math.min(...escolhida.planetas.map((p) => p.periodo ?? 1));
  const corpos = escolhida.planetas.map((p, i) => { const a = i * 2.4 + 0.9 + (calmo ? 0 : 2 * Math.PI * t / 6000 * rapido / (p.periodo ?? rapido)); return { p, x: w / 2 + Math.sin(a) * p.eixo * k, y: h / 2 + Math.cos(a) * p.eixo * k * 0.52, frente: Math.cos(a) > 0 }; });
  s.strokeStyle = 'rgba(243,241,236,.22)'; s.lineWidth = 1;
  for (const { p } of corpos) { s.beginPath(); s.ellipse(w / 2, h / 2, p.eixo * k, p.eixo * k * 0.52, 0, 0, 7); s.stroke(); }
  const cor = corDaEstrela(escolhida.temp), planeta = ({ p, x, y }) => {
    const r = 3.4 + Math.sqrt(p.raio ?? 11) * 2, d = Math.hypot(w / 2 - x, h / 2 - y) || 1, luz = s.createRadialGradient(x + (w / 2 - x) / d * r * 0.7, y + (h / 2 - y) / d * r * 0.7, 0, x, y, r * 1.1);
    luz.addColorStop(0, cor); luz.addColorStop(1, '#1b1815'); s.fillStyle = luz; s.beginPath(); s.arc(x, y, r, 0, 7); s.fill();
    s.fillStyle = '#f3f1ec'; s.font = '500 14px Hanken'; s.textAlign = 'center'; s.fillText(p.letra, x, y - r - 6);
  };
  corpos.filter((c) => !c.frente).forEach(planeta);
  const brilho = s.createRadialGradient(w / 2, h / 2, 0, w / 2, h / 2, estrela * 3.4);
  brilho.addColorStop(0, '#fff'); brilho.addColorStop(0.24, cor); brilho.addColorStop(0.32, `${cor}66`); brilho.addColorStop(1, `${cor}00`);
  s.fillStyle = brilho; s.beginPath(); s.arc(w / 2, h / 2, estrela * 3.4, 0, 7); s.fill();
  corpos.filter((c) => c.frente).forEach(planeta);
  por('escala').textContent = estrela > 4 ? L('Estrela e órbitas na mesma escala. Os planetas estão ampliados.', 'Star and orbits to scale. Planets are enlarged.') : L('Órbitas em escala. Estrela e planetas estão ampliados.', 'Orbits to scale. Star and planets are enlarged.');
  if (!calmo) requestAnimationFrame(sistema);
}
const medir = () => { const e = devicePixelRatio || 1; larg = tela.clientWidth; alto = tela.clientHeight; meio = larg > 900 ? (larg - 400) / 2 : larg / 2; tela.width = larg * e; tela.height = alto * e; g.setTransform(e, 0, 0, e, 0, 0); pedir(); };
new ResizeObserver(medir).observe(tela.parentElement);
const mexer = (dx, dy) => { const f = campo / Math.max(larg, alto) * R; olhar.az -= dx * f / Math.max(0.2, Math.cos(olhar.alt)); olhar.alt = Math.max(-89 * R, Math.min(89 * R, olhar.alt + dy * f)); pedir(); };
const aproximar = (f) => { campo = Math.max(8, Math.min(150, campo * f)); pedir(); };
const dedos = new Map(); let andou = 0;
tela.onpointerdown = (e) => { parado = true; cancelAnimationFrame(voo); tela.setPointerCapture(e.pointerId); dedos.set(e.pointerId, [e.offsetX, e.offsetY]); andou = 0; };
tela.onpointermove = (e) => {
  const antes = dedos.get(e.pointerId); if (!antes) return; const novo = [e.offsetX, e.offsetY];
  if (dedos.size === 2) { const outro = [...dedos].find(([i]) => i !== e.pointerId)[1], d = (a) => Math.hypot(a[0] - outro[0], a[1] - outro[1]); aproximar(d(antes) / Math.max(1, d(novo))); } else mexer(novo[0] - antes[0], novo[1] - antes[1]);
  andou += Math.hypot(novo[0] - antes[0], novo[1] - antes[1]); dedos.set(e.pointerId, novo);
};
tela.onpointerup = (e) => { dedos.delete(e.pointerId); if (andou > 5) return; const m = mundos.map((x) => ({ x, p: proj(x.v) })).filter((c) => c.p).map((c) => ({ ...c, d: Math.hypot(c.p[0] - e.offsetX, c.p[1] - e.offsetY) })).sort((a, b) => a.d - b.d)[0]; if (m?.d < 26) { escolher(m.x); setTimeout(() => verDePerto(m.x), calmo ? 0 : 1750); } };
tela.onpointercancel = (e) => dedos.delete(e.pointerId);
tela.addEventListener('wheel', (e) => { e.preventDefault(); parado = true; aproximar(Math.exp(e.deltaY * 0.0012)); }, { passive: false });
tela.onkeydown = (e) => { const a = { ArrowLeft: [60, 0], ArrowRight: [-60, 0], ArrowUp: [0, 60], ArrowDown: [0, -60] }[e.key]; if (a) mexer(...a); else if (e.key === '+' || e.key === '=') aproximar(0.85); else if (e.key === '-') aproximar(1.18); else return; e.preventDefault(); };
document.querySelectorAll('[data-camada]').forEach((b) => { b.onclick = () => { camada[b.dataset.camada] = !camada[b.dataset.camada]; b.setAttribute('aria-pressed', camada[b.dataset.camada]); pedir(); }; });
por('hora').oninput = ({ target }) => { if (aoVivo) base = Date.now(); aoVivo = false; minutos = Number(target.value); pedir(); };
por('agora').onclick = () => { aoVivo = true; minutos = 0; por('hora').value = 0; pedir(); };
por('nomes').innerHTML = [...mundos, ...nomes].map((n) => `<option value="${n.nome}">`).join('');
const simples = (t) => t.normalize('NFD').replace(/[\u0300-\u036f\s-]/g, '').toLowerCase();
por('busca').onchange = ({ target }) => { const q = simples(target.value); if (!q) return; const m = mundos.find((x) => simples(x.nome).startsWith(q)); if (m) return escolher(m); const n = nomes.find((x) => simples(x.nome).startsWith(q)); if (n) voar(n.v); target.setCustomValidity(n ? '' : L('Não encontrei essa estrela', 'Star not found')); target.reportValidity(); };
por('busca').oninput = ({ target }) => target.setCustomValidity('');
por('perto').onclick = () => verDePerto(escolhida);
por('viajar').onclick = () => viajar(escolhida);
const escreverLugar = () => { por('lugar').textContent = `${L('Céu de', 'Sky over')} ${lugar.nome}`; };
por('lugar').onclick = () => mudarLugar((novo) => { lugar = novo; LAT = lugar.lat * R; LON = lugar.lon; escreverLugar(); escolher(escolhida, false); girar(); if (camada.chao && altura(escolhida.v) < 0) { camada.chao = false; document.querySelector('[data-camada=chao]').setAttribute('aria-pressed', false); } voar(escolhida.v); });
escreverLugar();
setInterval(() => aoVivo && pedir(), 1000);
await document.fonts.ready; medir();
escolher(mundos.find((m) => m.nome === decodeURIComponent(location.hash.slice(1))) ?? mundos[0], false);
girar(); olhar = onde(escolhida.v);
por('destinos').replaceChildren(...mundos.map((m) => { const b = document.createElement('button'); b.type = 'button'; b.textContent = m.nome; b.onclick = () => escolher(m); return b; }));
const marcar = () => [...por('destinos').children].forEach((b, i) => b.setAttribute('aria-pressed', mundos[i] === escolhida));
marcar(); por('nome').addEventListener('mudou', marcar);
await foto.pronto;
if (!calmo) {
  const inicio = performance.now(), az = olhar.az;
  let antes = 0;
  const vivo = (agora) => {
    requestAnimationFrame(vivo);
    if (document.hidden || agora - antes < 30 || document.querySelector('dialog[open]')) return;
    const f = Math.min(1, (agora - inicio) / 3200), s = 1 - (1 - f) ** 3;
    if (!parado) { if (f < 1) { campo = 150 - 78 * s; olhar.az = az - (1 - s) * 50 * R; } else olhar.az += (agora - antes) * 0.000004; }
    antes = agora; pintar();
  };
  requestAnimationFrame(vivo);
} else pintar();
requestAnimationFrame(sistema);
