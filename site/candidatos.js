import { L } from './lingua.js';
import { duracao, numero, pegar, tom } from './mundos.js';

const por = (id) => document.getElementById(id);
const v = JSON.parse(await pegar('varredura.json') ?? 'null');
const ETAPAS = [
  ['lidas', L('estrelas examinadas', 'stars examined')],
  ['com_sinal', L('tinham uma queda de luz que se repete', 'had a repeating dip')],
  ['aprovadas_na_fisica', L('passaram nos testes de física', 'passed the physics tests')],
  ['iguais_em_cada_setor', L('tinham a mesma queda nos três meses', 'had the same dip in all three months')],
  ['sem_eco_do_telescopio', L('não eram defeito do próprio telescópio', 'were not caused by the telescope itself')],
  ['nao_variaveis', L('não eram estrelas que só pulsam', 'were not stars that simply pulsate')],
  ['sem_outra_estrela', L('não vinham de outra estrela', 'did not come from another star')],
  ['aprovadas_no_modelo', L('convenceram o modelo no modo exigente', 'convinced the model in strict mode')],
  ['voltaram_em_dados_novos', L('apareceram de novo nos meses guardados', 'showed up again in the held-back months')],
];
const koi = (n) => n.replace(/^K0*(\d+\.\d+)$/, 'KOI-$1');
if (!v) por('estado').textContent = L('A varredura está rodando. O resultado aparece aqui, com ou sem achados.', 'The survey is running. The result will appear here, with or without findings.');
else {
  const f = v.funil, maior = f.lidas;
  por('funil').innerHTML = ETAPAS.map(([k, t]) => `<li><strong>${numero(f[k])}</strong><span>${t}</span><i style="width:${Math.max(0.2, f[k] / maior * 100)}%"></i></li>`).join('');
  const k = v.controle;
  if (k?.lidas) por('controle').textContent = L(`Para testar a peneira, misturamos ${k.lidas} estrelas com planetas confirmados. ${k.voltaram_em_dados_novos} chegaram até o fim. Ou seja, ela também deixa planetas de verdade para trás.`, `To test the sieve, we mixed in ${k.lidas} stars with confirmed planets. ${k.voltaram_em_dados_novos} made it to the end. So it also leaves real planets behind.`);
  const voltou = v.candidatos.filter((c) => c.outros_setores?.voltou), sobrou = voltou.filter((c) => !c.ja_vista), vistas = voltou.filter((c) => c.ja_vista);
  const situacao = { CONFIRMED: L('planeta confirmado', 'confirmed planet'), CANDIDATE: L('candidato a planeta', 'planet candidate'), 'FALSE POSITIVE': L('falso planeta', 'false positive') };
  por('achados').hidden = !sobrou.length;
  por('estado').textContent = [sobrou.length ? '' : L('Nenhum sinal novo resistiu até o fim nesta varredura.', 'No new signal survived to the end of this survey.'), ...vistas.map((c) => L(`O sinal da estrela TIC ${Number(c.tic)} resistiu, mas o telescópio Kepler já o conhecia: ${koi(c.ja_vista.nome)}, ${situacao[c.ja_vista.situacao]}.`, `The signal from star TIC ${Number(c.tic)} survived, but the Kepler telescope already knew it: ${koi(c.ja_vista.nome)}, ${situacao[c.ja_vista.situacao]}.`))].filter(Boolean).join(' ');
  por('lista').innerHTML = sobrou.map((c, i) => `<article class="duas folha"><div><h3 class="numero">TIC ${Number(c.tic)}</h3><dl class="testes">${[
    [L('A luz cai a cada', 'The light dips every'), duracao(c.sinal.periodo)], [L('Profundidade', 'Depth'), `${numero(c.sinal.profundidade * 100, 3)}%`], [L('Tamanho, se for planeta', 'Size, if it is a planet'), Number.isFinite(c.raio_terras) ? `${numero(c.raio_terras, 1)} ${L('Terras', 'Earths')}` : L('estrela sem medida', 'star not measured')],
    [L('Nota do modelo', 'Model score'), `${Math.floor(c.nota * 100)}%`], [L('Meses guardados que confirmaram', 'Held-back months that agree'), numero(c.outros_setores.setores.filter((s) => s.sinal_ruido > 3).length)],
  ].map(([a, b]) => `<div><dt>${a}</dt><dd>${b}</dd></div>`).join('')}</dl></div><canvas id="c${i}" height="260" role="img" aria-label="${L('Queda de luz da estrela', 'Light dip of star')} TIC ${Number(c.tic)}"></canvas></article>`).join('');
  const desenhar = () => sobrou.forEach((c, i) => {
    const tela = por(`c${i}`), e = devicePixelRatio || 1, l = tela.clientWidth, a = 260, g = tela.getContext('2d'), d = c.dobrada, todos = d.map((x) => x[1]), b = Math.min(...todos), t = Math.max(...todos);
    tela.width = l * e; tela.height = a * e; tela.style.height = `${a}px`; g.scale(e, e); g.fillStyle = tom('destaque');
    for (const [h, q] of d) { g.beginPath(); g.arc((h - d[0][0]) / (d.at(-1)[0] - d[0][0]) * (l - 12) + 6, 14 + (t - q) / (t - b) * (a - 64), 4, 0, 7); g.fill(); }
    g.fillStyle = tom('tinta'); g.font = '500 15px Archivo'; g.fillText(`${numero(d[0][0], 1)} h`, 0, a - 6); g.textAlign = 'right'; g.fillText(`${numero(d.at(-1)[0], 1)} h`, l, a - 6);
  });
  if (sobrou.length) { await document.fonts.load('500 15px Archivo'); desenhar(); addEventListener('resize', desenhar); }
}
