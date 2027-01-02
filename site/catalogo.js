import { trazer } from './lingua.js';
import { duracao, mundos, numero, pegar } from './mundos.js';
const TICS = { 'WASP-18 b': 100100827, 'WASP-121 b': 22529346, 'Pi Mensae c': 261136679 };
const livro = (await pegar('previsoes.jsonl') ?? '').split('\n').filter(Boolean).map((l) => JSON.parse(l).previsao);
const fichas = (await Promise.all([...new Set(livro.map((p) => p.tic))].map(async (tic) => JSON.parse(await pegar(`estrelas/${tic}.json`) ?? 'null')))).filter((d) => d?.nome && !Object.values(TICS).includes(d.tic));
const lista = [
  ...mundos.flatMap((m) => m.planetas.map((p) => { const nome = `${m.nome} ${p.letra}`; return { nome, periodo: p.periodo, raio: p.raio, url: TICS[nome] ? `estrela.html?tic=${TICS[nome]}` : `ceu.html#${encodeURIComponent(m.nome)}` }; })),
  ...fichas.map((d) => ({ nome: d.nome, periodo: d.sinal.periodo, raio: d.raio_terras, url: `estrela.html?tic=${d.tic}` })),
].sort((x, y) => x.raio - y.raio);
document.getElementById('tabela').innerHTML = lista.map((p) => `<tr><td><a href="${p.url}">${p.nome}</a></td><td>${duracao(p.periodo)}</td><td>${numero(p.raio, 1)}</td></tr>`).join('');
const ceu = await (await trazer('dados/ceu.json')).json();
const ponto = (ra, dec) => { const r = (90 + dec) / 60 * 312, t = ra * Math.PI / 180; return [r * Math.sin(t), -r * Math.cos(t)]; };
let s = '<circle r="312" style="fill:var(--bloco);stroke:var(--tinta)" stroke-width="2"/><g fill="none" style="stroke:var(--fio)"><circle r="104"/><circle r="208"/><path d="M-312 0H312M0-312V312"/></g><path fill="none" style="stroke:var(--apagado)" d="';
for (const l of ceu.linhas) { let on = false; for (const [ra, dec] of l) { const [x, y] = ponto(ra, dec); if (dec > -30) { on = false; continue; } s += `${on ? 'L' : 'M'}${x.toFixed(1)} ${y.toFixed(1)}`; on = true; } }
s += '"/><g style="fill:var(--tinta)">';
for (let i = 0; i < ceu.estrelas.length; i += 4) { const [ra, dec, m] = ceu.estrelas.slice(i, i + 3); if (dec < -30 && m < 5) { const [x, y] = ponto(ra, dec); s += `<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="${(3.6 - 0.58 * m).toFixed(1)}"/>`; } }
s += '</g>';
const marcas = [...mundos.map((m) => ({ nome: m.nome, ra: m.ra, dec: m.dec, url: `ceu.html#${encodeURIComponent(m.nome)}` })), ...fichas.filter((d) => d.dec < -30).map((d) => ({ nome: d.nome.replace(/ b$/, ''), ra: d.ra, dec: d.dec, url: `estrela.html?tic=${d.tic}` }))];
for (const m of marcas) { const [x, y] = ponto(m.ra, m.dec), e = x > 190; s += `<a href="${m.url}"><circle cx="${x}" cy="${y}" r="9" style="fill:var(--destaque)"/><text x="${x + (e ? -15 : 15)}" y="${y + 6}" text-anchor="${e ? 'end' : 'start'}" font-size="17" font-weight="650" style="fill:var(--tinta);stroke:var(--bloco)" stroke-width="5" paint-order="stroke">${m.nome}</text></a>`; }
document.getElementById('mapa').innerHTML = s;
