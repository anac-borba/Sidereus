import { numero, pegar } from './mundos.js';
const por = (id) => document.getElementById(id);
const faltando = (id) => { por(id).className = 'espera'; por(id).textContent = 'Ainda não rodou com dados reais'; };
const [r, p, m, c, j, i] = await Promise.all(['reencontro.json', 'plantados.json', 'maquina.json', 'cegas.json', 'modelo.json', 'investigados/413162396.json'].map(async (n) => JSON.parse(await pegar(n) ?? 'null')));
if (r) {
  por('reencontro').textContent = `${r.planetas.filter((x) => x.achou).length} de ${r.planetas.length}`;
  por('reencontro-lista').textContent = r.planetas.map((x) => `${x.nome}: ${x.sinal ? `${numero(x.sinal.periodo, 4)} dias encontrados, ${numero(x.periodo_publicado, 4)} publicados` : 'não achou'}.`).join(' ');
} else faltando('reencontro');
if (p) {
  por('plantados').textContent = `${numero(100 * p.plantados.filter((x) => x.achou).length / p.plantados.length)}%`;
  if (p.estrelas > 1) por('plantados-onde').textContent = `Dos planetas falsos escondidos na luz de ${p.estrelas} estrelas reais, quantos apareceram.`;
  const dias = [...new Map(p.mapa.map((c) => [c.periodo[0], c.periodo])).values()], raios = [...new Map(p.mapa.map((c) => [c.raio[0], c.raio])).values()].reverse();
  const n = (v) => numero(v, v % 1 ? 1 : 0);
  por('mapa').innerHTML = `<thead><tr><th scope="col">Raios da Terra</th>${dias.map((d) => `<th scope="col">${n(d[0])} a ${n(d[1])} dias</th>`).join('')}</tr></thead><tbody>${raios.map((r0) => `<tr><th scope="row">${n(r0[0])} a ${n(r0[1])}</th>${dias.map((d) => { const c = p.mapa.find((x) => x.periodo[0] === d[0] && x.raio[0] === r0[0]); return c.taxa === null ? '<td>sem teste</td>' : `<td style="background:color-mix(in srgb,#c2410c ${Math.round(c.taxa * 100)}%,#fbe9dd);color:${c.taxa > 0.62 ? '#fff' : '#0c0c0f'}" title="${c.achados} de ${c.plantados}">${numero(c.taxa * 100)}%</td>`; }).join('')}</tr>`).join('')}</tbody>`;
  por('folha').hidden = false;
} else faltando('plantados');
if (m) {
  por('maquina').textContent = `${m.acertos} de ${m.total}`;
  por('maquina-falsos').textContent = `Ele também aceitou, por engano, ${m.impostores_apontados} de ${m.impostores} impostores.`;
} else faltando('maquina');
if (j) {
  por('juiz').textContent = `${numero(j.modelo.precisao * 100)}%`;
  por('juiz-texto').textContent = `De tudo que o modelo chama de planeta, quanto é planeta mesmo, em ${j.modelo.exemplos} sinais de estrelas que ele nunca viu. Com regras fixas, seriam ${numero(j.regra.precisao * 100)}%.`;
} else faltando('juiz');
if (i) {
  const desenhar = () => {
    const tela = por('impostor'), e = devicePixelRatio || 1, l = tela.clientWidth, a = 260, g = tela.getContext('2d'), d = i.junto.dobrada;
    tela.width = l * e; tela.height = a * e; tela.style.height = `${a}px`; g.scale(e, e);
    const fundo = Math.min(...d.map((v) => v[1])), x = (h) => (h - d[0][0]) / (d.at(-1)[0] - d[0][0]) * (l - 12) + 6, y = (q) => 20 + q / fundo * (a - 70);
    g.fillStyle = '#c2410c'; for (const [h, q] of d) { g.beginPath(); g.arc(x(h), y(q), 4, 0, 7); g.fill(); }
    g.fillStyle = '#0c0c0f'; g.font = '500 15px Archivo'; g.fillText(`${numero(d[0][0], 1)} h`, 0, a - 6); g.textAlign = 'right'; g.fillText(`${numero(d.at(-1)[0], 1)} h`, l, a - 6); g.textAlign = 'center'; g.fillText(`a luz cai ${numero(-fundo / 1e4, 1)}%`, l / 2, a - 6);
  };
  desenhar(); addEventListener('resize', desenhar);
}
if (c) {
  por('cegas').textContent = `${c.achou} de ${c.com_planeta}`;
  const passou = c.estrelas.filter((x) => x.achou && !x.sinal.fisica.reprovado_em.length).length;
  por('cegas-sem').textContent = `Desses, ${passou} passaram em todos os testes. Em ${c.sem_planeta} estrelas sem planeta conhecido, houve ${c.sinais_aprovados} ${c.sinais_aprovados === 1 ? 'alarme falso' : 'alarmes falsos'}.`;
} else faltando('cegas');
