import { L } from './lingua.js';
import { numero, pegar, tom } from './mundos.js';
const por = (id) => document.getElementById(id);
const faltando = (id) => { por(id).className = 'espera'; por(id).textContent = L('Ainda não rodou com dados reais', 'Not yet run on real data'); };
const [r, p, m, c, j, i, q] = await Promise.all(['reencontro.json', 'plantados.json', 'maquina.json', 'cegas.json', 'modelo.json', 'investigados/413162396.json', 'pequenos.json'].map(async (n) => JSON.parse(await pegar(n) ?? 'null')));
if (r) {
  por('reencontro').textContent = `${r.planetas.filter((x) => x.achou).length} ${L('de', 'of')} ${r.planetas.length}`;
  por('reencontro-lista').textContent = r.planetas.map((x) => `${x.nome}: ${x.sinal ? L(`${numero(x.sinal.periodo, 4)} dias encontrados, ${numero(x.periodo_publicado, 4)} publicados`, `${numero(x.sinal.periodo, 4)} days found, ${numero(x.periodo_publicado, 4)} published`) : L('não achou', 'not found')}.`).join(' ');
} else faltando('reencontro');
if (p) {
  por('plantados').textContent = `${numero(100 * p.plantados.filter((x) => x.achou).length / p.plantados.length)}%`;
  if (p.estrelas > 1) por('plantados-onde').textContent = L(`Dos planetas falsos escondidos na luz de ${p.estrelas} estrelas reais, quantos apareceram.`, `Of the fake planets hidden in the light of ${p.estrelas} real stars, how many were found.`);
  const dias = [...new Map(p.mapa.map((c) => [c.periodo[0], c.periodo])).values()], raios = [...new Map(p.mapa.map((c) => [c.raio[0], c.raio])).values()].reverse();
  const n = (v) => numero(v, v % 1 ? 1 : 0);
  por('mapa').innerHTML = `<thead><tr><th scope="col">${L('Raios da Terra', 'Earth radii')}</th>${dias.map((d) => `<th scope="col">${n(d[0])} ${L('a', 'to')} ${n(d[1])} ${L('dias', 'days')}</th>`).join('')}</tr></thead><tbody>${raios.map((r0) => `<tr><th scope="row">${n(r0[0])} ${L('a', 'to')} ${n(r0[1])}</th>${dias.map((d) => { const c = p.mapa.find((x) => x.periodo[0] === d[0] && x.raio[0] === r0[0]); return c.taxa === null ? `<td>${L('sem teste', 'not tested')}</td>` : `<td style="background:color-mix(in srgb,#c2410c ${Math.round(c.taxa * 100)}%,#fbe9dd);color:${c.taxa > 0.62 ? '#fff' : '#0c0c0f'}" title="${c.achados} ${L('de', 'of')} ${c.plantados}">${numero(c.taxa * 100)}%</td>`; }).join('')}</tr>`).join('')}</tbody>`;
  por('folha').hidden = false;
} else faltando('plantados');
if (m) {
  por('maquina').textContent = `${m.acertos} ${L('de', 'of')} ${m.total}`;
  por('maquina-falsos').textContent = L(`Ele também aceitou, por engano, ${m.impostores_apontados} de ${m.impostores} impostores.`, `It also wrongly accepted ${m.impostores_apontados} of ${m.impostores} impostors.`) + (m.exigente ? L(` No modo exigente, usado na varredura: ${m.exigente.acertos} planetas e ${m.exigente.impostores_apontados} impostores.`, ` In strict mode, used in the survey: ${m.exigente.acertos} planets and ${m.exigente.impostores_apontados} impostors.`) : '');
} else faltando('maquina');
if (j) {
  por('juiz').textContent = `${numero(j.modelo.precisao * 100)}%`;
  por('juiz-texto').textContent = L(`De tudo que o modelo chama de planeta, quanto é planeta mesmo, em ${j.modelo.exemplos} sinais de estrelas que ele nunca viu. Com regras fixas, seriam ${numero(j.regra.precisao * 100)}%.`, `Of everything the model calls a planet, how much really is one, over ${j.modelo.exemplos} signals from stars it never saw. Fixed rules would give ${numero(j.regra.precisao * 100)}%.`);
} else faltando('juiz');
if (i) {
  const desenhar = () => {
    const tela = por('impostor'), e = devicePixelRatio || 1, l = tela.clientWidth, a = 260, g = tela.getContext('2d'), d = i.junto.dobrada;
    tela.width = l * e; tela.height = a * e; tela.style.height = `${a}px`; g.scale(e, e);
    const fundo = Math.min(...d.map((v) => v[1])), x = (h) => (h - d[0][0]) / (d.at(-1)[0] - d[0][0]) * (l - 12) + 6, y = (q) => 20 + q / fundo * (a - 70);
    g.fillStyle = tom('destaque'); for (const [h, q] of d) { g.beginPath(); g.arc(x(h), y(q), 4, 0, 7); g.fill(); }
    g.fillStyle = tom('tinta'); g.font = '500 15px Archivo'; g.fillText(`${numero(d[0][0], 1)} h`, 0, a - 6); g.textAlign = 'right'; g.fillText(`${numero(d.at(-1)[0], 1)} h`, l, a - 6); g.textAlign = 'center'; g.fillText(`${L('a luz cai', 'the light dips')} ${numero(-fundo / 1e4, 1)}%`, l / 2, a - 6);
  };
  desenhar(); addEventListener('resize', desenhar);
}
if (q) {
  const faixas = [[0.8, 1.25], [1.25, 1.75], [1.75, 2.5], [2.5, 4]], parte = (l, t) => l.filter((x) => x.tentativas[t].achou).length / l.length, n = (v) => numero(v, v % 1 ? 2 : 0);
  por('pequenos').hidden = false;
  por('pequenos-texto').textContent = L(`Escondemos os mesmos ${q.plantados.length} planetas em um mês e em quatro meses de luz de ${q.estrelas} estrelas reais.`, `We hid the same ${q.plantados.length} planets in one month and in four months of light from ${q.estrelas} real stars.`);
  por('barras').innerHTML = faixas.map(([a, b]) => { const l = q.plantados.filter((x) => x.raio_terras >= a && x.raio_terras < b); return `<li><b>${n(a)} ${L('a', 'to')} ${n(b)} ${L('Terras', 'Earths')}</b>${[[0, L('1 mês', '1 month')], [1, L('4 meses', '4 months')]].map(([t, nome]) => `<div><span>${nome}</span><i style="width:${parte(l, t) * 100}%"></i><strong>${numero(parte(l, t) * 100)}%</strong></div>`).join('')}</li>`; }).join('');
  const fortes = q.plantados.map((x) => x.tentativas[1]).filter((t) => t.forca >= 8);
  por('pequenos-nota').textContent = L(`Quando a queda é 8 vezes mais forte que o ruído, ele acha ${numero(parte(q.plantados.filter((x) => x.tentativas[1].forca >= 8), 1) * 100)}% (${fortes.filter((t) => t.achou).length} de ${fortes.length}). Os outros se perdem no ruído do telescópio.`, `When the dip is 8 times stronger than the noise, it finds ${numero(parte(q.plantados.filter((x) => x.tentativas[1].forca >= 8), 1) * 100)}% (${fortes.filter((t) => t.achou).length} of ${fortes.length}). The rest are lost in the telescope’s noise.`);
}
if (c) {
  por('cegas').textContent = `${c.achou} ${L('de', 'of')} ${c.com_planeta}`;
  const passou = c.estrelas.filter((x) => x.achou && !x.sinal.fisica.reprovado_em.length).length;
  por('cegas-sem').textContent = L(`Desses, ${passou} passaram em todos os testes. Em ${c.sem_planeta} estrelas sem planeta conhecido, houve ${c.sinais_aprovados} ${c.sinais_aprovados === 1 ? 'alarme falso' : 'alarmes falsos'}.`, `Of those, ${passou} passed every test. Among ${c.sem_planeta} stars with no known planet, there ${c.sinais_aprovados === 1 ? 'was 1 false alarm' : `were ${c.sinais_aprovados} false alarms`}.`);
} else faltando('cegas');
