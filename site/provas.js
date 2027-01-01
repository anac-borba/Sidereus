import { numero, pegar } from './mundos.js';
const por = (id) => document.getElementById(id);
const faltando = (id) => { por(id).className = 'espera'; por(id).textContent = 'Ainda não rodou com dados reais'; };
const [r, p, m, c] = await Promise.all(['reencontro.json', 'plantados.json', 'maquina.json', 'cegas.json'].map(async (n) => JSON.parse(await pegar(n) ?? 'null')));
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
if (m) por('maquina').textContent = `${m.acertos} de ${m.total}`; else faltando('maquina');
if (c) {
  por('cegas').textContent = `${c.achou} de ${c.com_planeta}`;
  por('cegas-sem').textContent = `Em ${c.sem_planeta} estrelas sem planeta conhecido, ${c.sinais_aprovados} tiveram um sinal aprovado nos testes.`;
} else faltando('cegas');
