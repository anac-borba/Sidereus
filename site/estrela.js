import { L, local, pergunta } from './lingua.js';
import { corDaEstrela, duracao, numero, pegar, tom } from './mundos.js';
import { criarPassagem, tingir } from './passagem.js';
import { tocar } from './som.js';
import { fotografia } from './voo.js';
const por = (id) => document.getElementById(id);
const tic = Number(new URLSearchParams(location.search).get('tic')) || 100100827;
const fundo = (t) => (t < 5000 ? '#f0642f' : t < 6100 ? '#f3bd1d' : t < 7200 ? '#ffd34d' : '#7ea5ff');
const [cru, notas] = await Promise.all([pegar(`estrelas/${tic}.json`), pegar('exominer/notas.json')]);
const item = (a, b) => `<li><span>${a}</span><strong>${b}</strong></li>`;
const data = new Intl.DateTimeFormat(local, { day: 'numeric', month: 'long', hour: '2-digit', minute: '2-digit' });

function tela(id) {
  const c = por(id), e = devicePixelRatio || 1, l = c.clientWidth;
  c.dataset.a ??= c.getAttribute('height');
  const a = Number(c.dataset.a), g = c.getContext('2d');
  c.width = l * e; c.height = a * e; c.style.height = `${a}px`; g.scale(e, e); g.font = '500 15px Hanken'; g.fillStyle = tom('tinta');
  return { g, l, a };
}
function mostrar(d) {
  const s = d.sinal, impostor = tic === 413162396, nome = d.nome?.replace('pi Men', 'Pi Mensae') ?? `TIC ${tic}`;
  document.title = `${nome}, Sidereus`; por('nome').textContent = nome;
  document.body.style.setProperty('--fundo-estrela', fundo(d.temperatura)); document.body.style.setProperty('--estrela', corDaEstrela(d.temperatura));
  const lado = `${Math.max(6, 620 * Math.sqrt(s.profundidade))}px`; por('ponto').style.width = lado; por('ponto').style.height = lado;
  por('resumo').textContent = impostor
    ? L(`Parecia um planeta: a luz cai a cada ${duracao(s.periodo)}. São duas estrelas girando juntas, e a menor passa na frente da maior.`, `It looked like a planet: the light dips every ${duracao(s.periodo)}. It is two stars orbiting each other, and the smaller one crosses in front of the larger.`)
    : L(`Um planeta ${d.raio_terras > 8 ? 'gigante' : 'pequeno'}, ${numero(d.raio_terras, 1)} vezes mais largo que a Terra. O ano dele dura ${duracao(s.periodo)}.`, `A ${d.raio_terras > 8 ? 'giant' : 'small'} planet, ${numero(d.raio_terras, 1)} times as wide as Earth. Its year lasts ${duracao(s.periodo)}.`);
  por('legenda').textContent = `${L(`As passagens do setor ${d.setor_da_luz}, uma em cima da outra. A luz cai`, `The transits of sector ${d.setor_da_luz}, stacked. The light dips`)} ${numero(s.profundidade * 100, s.profundidade < 0.001 ? 3 : 1)}%.`;
  por('testes').innerHTML = d.testes.map((t) => item(pergunta(t), t.passou === null ? L('Sem dados', 'No data') : t.passou ? L('Sim', 'Yes') : L('Não', 'No'))).join('');
  const nota = JSON.parse(notas ?? '{}')[tic], juiz = (n, v, t) => `<li><div><b>${n}</b><span>${t}</span></div><strong>${v}</strong></li>`;
  por('juizes').innerHTML = juiz(L('Física', 'Physics'), `${d.fisica.passou} ${L('de', 'of')} ${d.fisica.feitos}`, L('Testes aprovados, sem inteligência artificial', 'Tests passed, no artificial intelligence'))
    + juiz('Sidereus', `${numero(d.nota_sidereus * 100)}%`, L('Modelo do projeto, treinado sem ver esta estrela', 'This project’s model, trained without seeing this star'))
    + juiz('ExoMiner++', nota === undefined ? L('Sem nota', 'No score') : `${Math.floor(nota * 100)}%`, L('Modelo da NASA, sem nenhuma alteração', 'NASA’s model, unchanged'));
  if (impostor) por('discordam').textContent = L('Os testes de física aprovaram, e os dois modelos desconfiaram. O telescópio Gaia resolveu: a estrela balança com a força de outra estrela.', 'The physics tests passed it, and both models were suspicious. The Gaia telescope settled it: the star wobbles, pulled by another star.');
  else if (nota !== undefined && (nota > 0.5) !== (d.nota_sidereus > 0.5)) por('discordam').textContent = L('Os dois modelos discordam neste caso.', 'The two models disagree here.');
  por('mes').textContent = L(`O brilho da estrela no setor ${d.setor_da_luz}, como o telescópio mediu, antes de qualquer limpeza.`, `The star’s brightness in sector ${d.setor_da_luz}, as the telescope measured it, before any cleaning.`);
  por('quedas').innerHTML = d.quedas.map((q) => item(data.format(new Date(q.meio_utc)), `± ${Math.max(1, Math.ceil(q.erro_horas * 60))} min`)).join('');
  const v = d.previsao_do_passado;
  por('volta').textContent = `${L('Horário do seu aparelho.', 'Times shown in your device’s time zone.')} ${v?.sigmas !== undefined ? L(`Teste: sem ver o setor ${v.setor}, o programa previu as quedas dele com ${numero(Math.abs(v.diferenca_minutos), 1)} ${Math.abs(v.diferenca_minutos) < 2 ? 'minuto' : 'minutos'} de diferença.`, `Test: without seeing sector ${v.setor}, the program predicted its dips to within ${numero(Math.abs(v.diferenca_minutos), 1)} minutes.`) : L('Esta estrela tem poucos meses de dados para testar a previsão no passado.', 'This star has too few months of data to test a prediction in the past.')}`;
  por('origem').innerHTML = [[L('Nome no TESS', 'TESS name'), `TIC ${tic}`], [L('Meses usados', 'Months used'), `${L('setores', 'sectors')} ${d.setores_usados.join(', ')}`], [L('Passagens medidas', 'Transits measured'), numero(d.passagens_medidas)], [L('Período', 'Period'), `${numero(s.periodo, 6)} ${L('dias', 'days')}`], [L('Estrela', 'Star'), `${numero(d.temperatura)} K, ${numero(d.raio_estrela, 2)} ${L('do Sol', 'of the Sun')}`], [L('Calculado em', 'Computed on'), new Date(d.feito_em).toLocaleDateString(local)]].map(([a, b]) => `<div><dt>${a}</dt><dd>${b}</dd></div>`).join('');
  desenhar(d);
}
function desenhar(d) {
  { const { g, l, a } = tela('luz'), v = d.luz, s = d.sinal, o = v.map((x) => x[1]).sort((x, y) => x - y), b = o[Math.floor(o.length * 0.002)], t = o[Math.floor(o.length * 0.998)], t0 = v[0][0], t1 = v.at(-1)[0];
    for (const [x, q] of v) { const f = ((x - s.t0 + s.periodo / 2) % s.periodo + s.periodo) % s.periodo - s.periodo / 2, no = Math.abs(f) < s.duracao / 2; g.fillStyle = no ? tom('destaque') : tom('apagado'); const r = no ? 4 : 2.4; g.fillRect((x - t0) / (t1 - t0) * (l - 4), 14 + (t - Math.max(b, Math.min(t, q))) / (t - b) * (a - 56), r, r); }
    g.fillStyle = tom('tinta'); g.fillText(L('dia 0', 'day 0'), 0, a - 6); g.textAlign = 'right'; g.fillText(`${L('dia', 'day')} ${numero(t1 - t0)}`, l, a - 6); }
}
if (!cru) { por('nome').textContent = L('Estrela não encontrada', 'Star not found'); por('resumo').innerHTML = L('Esta estrela ainda não tem página. Veja o <a href="catalogo.html">catálogo</a>.', 'This star has no page yet. See the <a href="catalogo.html">catalogue</a>.'); document.querySelector('.conteudo').hidden = true; } else {
  const d = JSON.parse(cru); await document.fonts.load('500 15px Hanken'); mostrar(d);
  const cor = corDaEstrela(d.temperatura), sol = await fotografia('sol-disco'), h = d.dobrada.at(-1)[0];
  if (sol) por('disco').prepend(tingir(sol, cor));
  por('horas').textContent = L(`${numero(2 * h, 1)} horas de luz. Cada ponto foi medido pelo TESS. Estrela e objeto em escala.`, `${numero(2 * h, 1)} hours of light. Each dot was measured by TESS. Star and object to scale.`);
  const passagem = await criarPassagem(por('queda'), { pontos: d.dobrada, razao: Math.sqrt(d.sinal.profundidade), duracao: d.sinal.duracao * 24, cor }); addEventListener('resize', () => desenhar(d));
  const sons = [['ouvir-queda', 'queda', d.dobrada.map((v) => v[1]), 7], ['ouvir-luz', 'luz', d.luz.map((v) => v[1]), 16]];
  for (const [botao, tela, valores, tempo] of sons) {
    const b = por(botao), nome = b.textContent, agulha = document.createElement('span'); let parar = null;
    agulha.className = 'agulha'; agulha.hidden = true; por(tela).parentElement.append(agulha);
    b.onclick = () => {
      if (parar) return parar();
      b.textContent = L('Parar', 'Stop'); agulha.hidden = tela === 'queda';
      parar = tocar(valores, tempo, (f) => { if (tela === 'queda') passagem.ir(f); else agulha.style.left = `${f * 100}%`; }, () => { parar = null; if (tela === 'queda') passagem.ir(null); b.textContent = nome; agulha.hidden = true; });
    };
  }
}
