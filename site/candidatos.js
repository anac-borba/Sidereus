import { L } from './lingua.js';
import { duracao, numero, pegar, tom } from './mundos.js';
import { criarPeneira } from './peneira.js';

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
  ['resistiram_a_conferencia', L('resistiram à conferência com todos os meses', 'survived the check against every month')],
];
const NOTAS = {
  594723: L('Seria um Júpiter inchado, colado na estrela. Mas uma estrela anã muito pequena faz a mesma sombra, e só medir a massa resolve. O programa da própria NASA também enxerga esta queda.', 'It would be an inflated Jupiter, right next to its star. But a very small dwarf star casts the same shadow, and only measuring its mass will tell. NASA’s own pipeline also sees this dip.'),
  322705950: L('Seria um pequeno Netuno em volta de uma estrela vizinha, a 197 anos-luz. A queda é rasa e só foi vista sete vezes, então precisa de mais observações.', 'It would be a small Neptune around a nearby star, 197 light-years away. The dip is shallow and was seen only seven times, so it needs more observations.'),
};
const koi = (n) => n.replace(/^K0*(\d+\.\d+)$/, 'KOI-$1');
if (!v) por('estado').textContent = L('A varredura está rodando. O resultado aparece aqui, com ou sem achados.', 'The survey is running. The result will appear here, with or without findings.');
else {
  const f = v.funil, maior = f.lidas, fortes = v.candidatos.filter((c) => c.outros_setores?.conferencia?.resistiu).sort((a, b) => b.sinal.sinal_ruido - a.sinal.sinal_ruido), sobrou = fortes.filter((c) => !c.ja_vista), vistas = fortes.filter((c) => c.ja_vista);
  por('funil').innerHTML = ETAPAS.map(([k, t]) => `<li><strong>${numero(f[k])}</strong><span>${t}</span><i style="width:${Math.max(0.2, f[k] / maior * 100)}%"></i></li>`).join('');
  const cena = por('peneira'), pintar = matchMedia('(prefers-reduced-motion:reduce)').matches ? null : criarPeneira(por('pontos'), f.lidas, f.resistiram_a_conferencia);
  if (pintar) {
    por('funil').classList.add('fora'); cena.hidden = false;
    const passos = ETAPAS.map(([c]) => Math.max(f[c], 0.001)), suave = (x) => x * x * (3 - 2 * x), prende = (x) => Math.min(1, Math.max(0, x)), sobra = f.resistiram_a_conferencia > 0;
    const fecho = L(`${sobrou.length} ${sobrou.length === 1 ? 'candidato novo' : 'candidatos novos'}. ${vistas.length ? `Os outros ${vistas.length} o telescópio Kepler já conhecia.` : ''}`, `${sobrou.length} new ${sobrou.length === 1 ? 'candidate' : 'candidates'}. ${vistas.length ? `The Kepler telescope already knew the other ${vistas.length}.` : ''}`);
    let pedido = 0, perto = false, mostrado = -1;
    const quadro = (agora) => {
      const r = cena.getBoundingClientRect(), a = prende(-r.top / (r.height - innerHeight)), onde = prende(a / 0.86) * (passos.length - 1), i = Math.min(passos.length - 2, Math.floor(onde)), s = suave(prende((onde - i - 0.35) / 0.55));
      const vivos = Math.exp(Math.log(passos[i]) * (1 - s) + Math.log(passos[i + 1]) * s), z = sobra ? suave(prende((a - 0.86) / 0.12)) : 0, qual = z > 0.5 ? passos.length : s > 0.5 ? i + 1 : i;
      pintar(vivos, Math.exp(Math.log(70) * z), agora);
      por('pn-numero').textContent = numero(Math.round(vivos));
      if (qual !== mostrado) { mostrado = qual; por('pn-texto').textContent = ETAPAS[qual]?.[1] ?? fecho; por('pn-texto').animate([{ opacity: 0, transform: 'translateY(16px)' }, { opacity: 1, transform: 'none' }], { duration: 500, easing: 'ease-out' }); }
      if (perto) pedido = requestAnimationFrame(quadro);
    };
    new IntersectionObserver(([x]) => { perto = x.isIntersecting; cancelAnimationFrame(pedido); if (perto) pedido = requestAnimationFrame(quadro); }, { rootMargin: '20% 0px' }).observe(cena);
  }
  const k = v.controle;
  if (k?.lidas) por('controle').textContent = L(`Para testar a busca, misturamos ${k.lidas} estrelas com planetas confirmados. ${k.resistiram_a_conferencia} chegaram até o fim. Ou seja, ela também deixa planetas de verdade para trás.`, `To test the search, we mixed in ${k.lidas} stars with confirmed planets. ${k.resistiram_a_conferencia} made it to the end. So it also leaves real planets behind.`);
  
  const situacao = { CONFIRMED: L('planeta confirmado', 'confirmed planet'), CANDIDATE: L('candidato a planeta', 'planet candidate'), 'FALSE POSITIVE': L('falso planeta', 'false positive') };
  por('achados').hidden = !sobrou.length;
  por('estado').textContent = [sobrou.length ? L(`${sobrou.length === 1 ? 'Um sinal novo resistiu' : `${sobrou.length} sinais novos resistiram`} até o fim.`, `${sobrou.length} new ${sobrou.length === 1 ? 'signal' : 'signals'} survived to the end.`) : L('Nenhum sinal novo resistiu até o fim.', 'No new signal survived to the end.'), ...vistas.map((c) => L(`O sinal da estrela TIC ${Number(c.tic)} também resistiu, mas o telescópio Kepler já o conhecia: ${koi(c.ja_vista.nome)}, ${situacao[c.ja_vista.situacao]}.`, `The signal from star TIC ${Number(c.tic)} survived too, but the Kepler telescope already knew it: ${koi(c.ja_vista.nome)}, ${situacao[c.ja_vista.situacao]}.`))].filter(Boolean).join(' ');
  por('lista').innerHTML = sobrou.map((c, i) => `<article class="duas folha"><div><h3 class="numero">TIC ${Number(c.tic)}</h3>${NOTAS[c.tic] ? `<p class="lide">${NOTAS[c.tic]}</p>` : ''}<dl class="testes">${[
    [L('A luz cai a cada', 'The light dips every'), duracao(c.sinal.periodo)], [L('Profundidade', 'Depth'), `${numero(c.sinal.profundidade * 100, 3)}%`], [L('Tamanho, se for planeta', 'Size, if it is a planet'), Number.isFinite(c.raio_terras) ? `${numero(c.raio_terras, 1)} ${L('Terras', 'Earths')}` : L('estrela sem medida', 'star not measured')],
    [L('Nota do modelo', 'Model score'), `${Math.floor(c.nota * 100)}%`], [L('Meses guardados que confirmaram', 'Held-back months that agree'), numero(c.outros_setores.setores.filter((s) => s.sinal_ruido > 3).length)],
  ].map(([a, b]) => `<div><dt>${a}</dt><dd>${b}</dd></div>`).join('')}</dl></div><canvas id="c${i}" height="260" role="img" aria-label="${L('Queda de luz da estrela', 'Light dip of star')} TIC ${Number(c.tic)}"></canvas></article>`).join('');
  const desenhar = () => sobrou.forEach((c, i) => {
    const tela = por(`c${i}`), e = devicePixelRatio || 1, l = tela.clientWidth, a = 260, g = tela.getContext('2d'), d = c.dobrada, todos = d.map((x) => x[1]), b = Math.min(...todos), t = Math.max(...todos);
    tela.width = l * e; tela.height = a * e; tela.style.height = `${a}px`; g.scale(e, e); g.fillStyle = tom('destaque');
    for (const [h, q] of d) { g.beginPath(); g.arc((h - d[0][0]) / (d.at(-1)[0] - d[0][0]) * (l - 12) + 6, 14 + (t - q) / (t - b) * (a - 64), 4, 0, 7); g.fill(); }
    g.fillStyle = tom('tinta'); g.font = '500 15px Hanken'; g.fillText(`${numero(d[0][0], 1)} h`, 0, a - 6); g.textAlign = 'right'; g.fillText(`${numero(d.at(-1)[0], 1)} h`, l, a - 6);
  });
  if (sobrou.length) { await document.fonts.load('500 15px Hanken'); desenhar(); addEventListener('resize', desenhar); }
}
