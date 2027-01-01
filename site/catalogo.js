import { duracao, mundos, numero } from './mundos.js';
const lista = mundos.flatMap((m) => m.planetas.map((p) => ({ ...p, estrela: m.nome }))).sort((a, b) => a.raio - b.raio);
document.getElementById('tabela').innerHTML = lista.map((p) => `<tr><td><a href="ceu.html#${encodeURIComponent(p.estrela)}">${p.estrela} ${p.letra}</a></td><td>${duracao(p.periodo)}</td><td>${numero(p.raio, 1)}</td></tr>`).join('');
const ceu = await (await fetch('dados/ceu.json')).json();
const ponto = (ra, dec) => { const r = (90 + dec) / 60 * 312, t = ra * Math.PI / 180; return [r * Math.sin(t), -r * Math.cos(t)]; };
let s = '<circle r="312" fill="#f6f9fc" stroke="#12305c" stroke-width="2"/><g fill="none" stroke="#b3c3d5"><circle r="104"/><circle r="208"/><path d="M-312 0H312M0-312V312"/></g><path fill="none" stroke="#8ca3bd" d="';
for (const l of ceu.linhas) { let on = false; for (const [ra, dec] of l) { const [x, y] = ponto(ra, dec); if (dec > -30) { on = false; continue; } s += `${on ? 'L' : 'M'}${x.toFixed(1)} ${y.toFixed(1)}`; on = true; } }
s += '"/><g fill="#12305c">';
for (let i = 0; i < ceu.estrelas.length; i += 4) { const [ra, dec, m] = ceu.estrelas.slice(i, i + 3); if (dec < -30 && m < 5) { const [x, y] = ponto(ra, dec); s += `<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="${(3.6 - 0.58 * m).toFixed(1)}"/>`; } }
s += '</g>';
for (const m of mundos) { const [x, y] = ponto(m.ra, m.dec), e = x > 190; s += `<a href="ceu.html#${encodeURIComponent(m.nome)}"><circle cx="${x}" cy="${y}" r="9" fill="#a3122f"/><text x="${x + (e ? -15 : 15)}" y="${y + 6}" text-anchor="${e ? 'end' : 'start'}" font-size="17" font-weight="650" fill="#12305c" stroke="#f6f9fc" stroke-width="5" paint-order="stroke">${m.nome}</text></a>`; }
document.getElementById('mapa').innerHTML = s;
