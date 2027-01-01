import { corDaEstrela, duracao, numero, pegar } from './mundos.js';
const por = (id) => document.getElementById(id);
const tic = Number(new URLSearchParams(location.search).get('tic')) || 100100827;
const fundo = (t) => (t < 5000 ? '#f0642f' : t < 6100 ? '#f3bd1d' : t < 7200 ? '#ffd34d' : '#7ea5ff');
const [cru, notas] = await Promise.all([pegar(`estrelas/${tic}.json`), pegar('exominer/notas.json')]);
const item = (a, b) => `<li><span>${a}</span><strong>${b}</strong></li>`;
const data = new Intl.DateTimeFormat('pt-BR', { day: 'numeric', month: 'long', hour: '2-digit', minute: '2-digit' });

function tela(id) {
  const c = por(id), e = devicePixelRatio || 1, l = c.clientWidth;
  c.dataset.a ??= c.getAttribute('height');
  const a = Number(c.dataset.a), g = c.getContext('2d');
  c.width = l * e; c.height = a * e; c.style.height = `${a}px`; g.scale(e, e); g.font = '500 15px Archivo'; g.fillStyle = '#0c0c0f';
  return { g, l, a };
}
function mostrar(d) {
  const s = d.sinal, impostor = tic === 413162396, nome = d.nome?.replace('pi Men', 'Pi Mensae') ?? `TIC ${tic}`;
  document.title = `${nome}, Sidereus`; por('nome').textContent = nome;
  document.body.style.setProperty('--fundo-estrela', fundo(d.temperatura)); document.body.style.setProperty('--estrela', corDaEstrela(d.temperatura));
  const lado = `${Math.max(6, 620 * Math.sqrt(s.profundidade))}px`; por('ponto').style.width = lado; por('ponto').style.height = lado;
  por('resumo').textContent = impostor
    ? `Parecia um planeta: a luz cai a cada ${duracao(s.periodo)}. São duas estrelas girando juntas, e a menor passa na frente da maior.`
    : `Um planeta ${d.raio_terras > 8 ? 'gigante' : 'pequeno'}, ${numero(d.raio_terras, 1)} vezes mais largo que a Terra. O ano dele dura ${duracao(s.periodo)}.`;
  por('legenda').textContent = `As passagens do setor ${d.setor_da_luz}, uma em cima da outra. A luz cai ${numero(s.profundidade * 100, s.profundidade < 0.001 ? 3 : 1)}%.`;
  por('testes').innerHTML = d.testes.map((t) => item(t.pergunta, t.passou === null ? 'Sem dados' : t.passou ? 'Sim' : 'Não')).join('');
  const nota = JSON.parse(notas ?? '{}')[tic], juiz = (n, v, t) => `<li><div><b>${n}</b><span>${t}</span></div><strong>${v}</strong></li>`;
  por('juizes').innerHTML = juiz('Física', `${d.fisica.passou} de ${d.fisica.feitos}`, 'Testes aprovados, sem inteligência artificial')
    + juiz('Sidereus', `${numero(d.nota_sidereus * 100)}%`, 'Modelo do projeto, treinado sem ver esta estrela')
    + juiz('ExoMiner++', nota === undefined ? 'Sem nota' : `${Math.floor(nota * 100)}%`, 'Modelo da NASA, sem nenhuma alteração');
  if (impostor) por('discordam').textContent = 'Os testes de física aprovaram, e os dois modelos desconfiaram. O telescópio Gaia resolveu: a estrela balança com a força de outra estrela.';
  else if (nota !== undefined && (nota > 0.5) !== (d.nota_sidereus > 0.5)) por('discordam').textContent = 'Os dois modelos discordam neste caso.';
  por('mes').textContent = `O brilho da estrela no setor ${d.setor_da_luz}, como o telescópio mediu, antes de qualquer limpeza.`;
  por('quedas').innerHTML = d.quedas.map((q) => item(data.format(new Date(q.meio_utc)), `± ${Math.max(1, Math.ceil(q.erro_horas * 60))} min`)).join('');
  const v = d.previsao_do_passado;
  por('volta').textContent = `Horário do seu aparelho. ${v?.sigmas !== undefined ? `Teste: sem ver o setor ${v.setor}, o programa previu as quedas dele com ${numero(Math.abs(v.diferenca_minutos), 1)} ${Math.abs(v.diferenca_minutos) < 2 ? 'minuto' : 'minutos'} de diferença.` : 'Esta estrela tem poucos meses de dados para testar a previsão no passado.'}`;
  por('origem').innerHTML = [['Nome no TESS', `TIC ${tic}`], ['Meses usados', `setores ${d.setores_usados.join(', ')}`], ['Passagens medidas', numero(d.passagens_medidas)], ['Período', `${numero(s.periodo, 6)} dias`], ['Estrela', `${numero(d.temperatura)} K, ${numero(d.raio_estrela, 2)} do Sol`], ['Calculado em', new Date(d.feito_em).toLocaleDateString('pt-BR')]].map(([a, b]) => `<div><dt>${a}</dt><dd>${b}</dd></div>`).join('');
  desenhar(d);
}
function desenhar(d) {
  { const { g, l, a } = tela('queda'), v = d.dobrada, m = Math.min(...v.map((x) => x[1])), h = v.at(-1)[0];
    g.fillStyle = '#d9480f'; for (const [t, q] of v) { g.beginPath(); g.arc((t + h) / (2 * h) * (l - 12) + 6, 24 + q / m * (a - 84), 4.5, 0, 7); g.fill(); }
    g.fillStyle = '#0c0c0f'; g.fillText(`${numero(-h, 1)} h`, 0, a - 6); g.textAlign = 'center'; g.fillText('meio da passagem', l / 2, a - 6); g.textAlign = 'right'; g.fillText(`${numero(h, 1)} h`, l, a - 6); }
  { const { g, l, a } = tela('luz'), v = d.luz, s = d.sinal, o = v.map((x) => x[1]).sort((x, y) => x - y), b = o[Math.floor(o.length * 0.002)], t = o[Math.floor(o.length * 0.998)], t0 = v[0][0], t1 = v.at(-1)[0];
    for (const [x, q] of v) { const f = ((x - s.t0 + s.periodo / 2) % s.periodo + s.periodo) % s.periodo - s.periodo / 2, no = Math.abs(f) < s.duracao / 2; g.fillStyle = no ? '#d9480f' : '#77777f'; const r = no ? 4 : 2.4; g.fillRect((x - t0) / (t1 - t0) * (l - 4), 14 + (t - Math.max(b, Math.min(t, q))) / (t - b) * (a - 56), r, r); }
    g.fillStyle = '#0c0c0f'; g.fillText('dia 0', 0, a - 6); g.textAlign = 'right'; g.fillText(`dia ${numero(t1 - t0)}`, l, a - 6); }
}
if (!cru) { por('nome').textContent = 'Estrela não encontrada'; por('resumo').innerHTML = 'Esta estrela ainda não tem página. Veja o <a href="catalogo.html">catálogo</a>.'; document.querySelector('.conteudo').hidden = true; } else {
  const d = JSON.parse(cru); await document.fonts.load('500 15px Archivo'); mostrar(d); addEventListener('resize', () => desenhar(d));
}
