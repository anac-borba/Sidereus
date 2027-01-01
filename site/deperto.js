import { criarAstro } from './astro.js';
import { L } from './lingua.js';
import { duracao, numero } from './mundos.js';

const HISTORIAS = {
  'TOI-700': ['Uma anã vermelha calma', 'Tem menos da metade do tamanho do Sol e metade do calor dele. Em 11 meses de observação, não teve nenhuma explosão. Um estudante do ensino médio ajudou a perceber que ela estava catalogada do tamanho errado, e foi isso que revelou que um dos planetas era parecido com a Terra.'],
  'TOI-700 b': ['Do tamanho da Terra', 'É quase igual à Terra em tamanho e deve ser rochoso, mas fica perto demais da estrela: o ano dele dura só dez dias.'],
  'TOI-700 c': ['O maior da família', 'Tem duas vezes e meia a largura da Terra e deve ser feito principalmente de gás, como um Netuno pequeno.'],
  'TOI-700 d': ['O que pode ter água', 'Foi o primeiro planeta do tamanho da Terra que o TESS achou na zona habitável, a distância certa para existir água líquida. Se há mesmo água, ninguém sabe ainda.'],
  'TOI-700 e': ['O último a aparecer', 'Um pouco menor que a Terra, fica entre os vizinhos c e d. Só foi encontrado depois deles, com mais observações do TESS.'],
  'Pi Mensae': ['Quase um segundo Sol', 'É parecida com o Sol e dá para ver a olho nu, em um lugar bem escuro. Em quase todo o Brasil, ela nunca se põe.'],
  'Pi Mensae c': ['O primeiro do TESS', 'Foi a primeira descoberta anunciada do telescópio TESS, em 2018. O Sidereus não o encontrou na primeira tentativa. O conserto desse erro deixou o programa melhor.'],
  'WASP-18': ['A estrela com um gigante colado', 'Um pouco maior e mais quente que o Sol. O planeta dela passa tão perto que completa a volta antes de um dia da Terra terminar.'],
  'WASP-18 b': ['O ano de 23 horas', 'É mais largo que Júpiter e vive colado na estrela. Foi o primeiro planeta que o Sidereus reencontrou em dados reais, sem saber o período.'],
  'WASP-121': ['A estrela que rouba um planeta', 'Mais brilhante e mais quente que o Sol. A radiação dela aquece tanto o planeta vizinho que o ar dele escapa para o espaço.'],
  'WASP-121 b': ['O planeta de metal', 'É tão quente que ferro e magnésio viram gás e escapam para o espaço. A gravidade da estrela puxa com tanta força que ele ficou com a forma de uma bola de futebol americano.'],
  'LHS 3844': ['Pequena e fria', 'Uma anã vermelha com um quinto da largura do Sol. Está a menos de 50 anos-luz, perto para os padrões da galáxia.'],
  'LHS 3844 b': ['A rocha nua', 'Dá a volta na estrela em 11 horas. O telescópio Spitzer mostrou que quase não deve ter ar: a superfície parece rocha vulcânica escura, como as manchas da Lua.'],
  '59 Virginis': ['A estrela do planeta rosa', 'Parecida com o Sol, um pouco mais quente. É fraca, mas dá para ver sem telescópio em um lugar escuro, na constelação de Virgem.'],
  '59 Virginis b': ['O planeta rosa', 'Ainda brilha com o calor do próprio nascimento. Quem chegasse perto veria a cor de uma flor de cerejeira escura. É um dos raros mundos de outra estrela que já foram fotografados, pelo telescópio Subaru, no Havaí.'],
};
const INGLES = {
  'TOI-700': ['A calm red dwarf', 'It is less than half the size of the Sun and a little over half as hot. In 11 months of observation it had no flares. A high school student helped notice that it had been catalogued with the wrong size, and that revealed one of its planets was similar to Earth.'],
  'TOI-700 b': ['The size of Earth', 'It is almost exactly Earth-sized and probably rocky, but it sits too close to its star: its year lasts only ten days.'],
  'TOI-700 c': ['The largest of the family', 'It is two and a half times as wide as Earth and is probably mostly gas, like a small Neptune.'],
  'TOI-700 d': ['The one that could have water', 'It was the first Earth-sized planet TESS found in the habitable zone, the right distance for liquid water. Nobody knows yet whether there is any.'],
  'TOI-700 e': ['The last to show up', 'Slightly smaller than Earth, it sits between its neighbours c and d. It was found after them, with more TESS observations.'],
  'Pi Mensae': ['Almost a second Sun', 'It is similar to the Sun and visible to the naked eye from a very dark place. From most of Brazil it never sets.'],
  'Pi Mensae c': ['The first from TESS', 'It was the first discovery announced by the TESS telescope, in 2018. Sidereus missed it on the first attempt. Fixing that mistake made the program better.'],
  'WASP-18': ['The star with a giant next door', 'A little larger and hotter than the Sun. Its planet is so close that it completes an orbit before a day on Earth is over.'],
  'WASP-18 b': ['The 23-hour year', 'It is wider than Jupiter and lives right next to its star. It was the first planet Sidereus recovered from real data without knowing the period.'],
  'WASP-121': ['The star that strips a planet', 'Brighter and hotter than the Sun. Its radiation heats the nearby planet so much that the air escapes into space.'],
  'WASP-121 b': ['The metal planet', 'It is so hot that iron and magnesium turn to gas and escape into space. The star pulls so hard that the planet is stretched into the shape of an American football.'],
  'LHS 3844': ['Small and cool', 'A red dwarf one fifth as wide as the Sun. It is less than 50 light-years away, close by galactic standards.'],
  'LHS 3844 b': ['The bare rock', 'It circles its star in 11 hours. The Spitzer telescope showed that it probably has almost no air: the surface looks like dark volcanic rock, like the dark patches on the Moon.'],
  '59 Virginis': ['The star of the pink planet', 'Similar to the Sun, slightly hotter. It is faint, but visible without a telescope from a dark place, in the constellation Virgo.'],
  '59 Virginis b': ['The pink planet', 'It still glows with the heat of its own birth. Up close it would have the colour of a dark cherry blossom. It is one of the few worlds around another star ever photographed, by the Subaru telescope in Hawaii.'],
};
const CORES = {
  '59 Virginis b': [1, ['#8f2f5c', '#e58fb0', '#ffd3df']], 'WASP-121 b': [1, ['#7a1b0c', '#ff7a2e', '#ffe3a0']], 'WASP-18 b': [1, ['#5a1420', '#c8452f', '#ffb98a']], 'Pi Mensae c': [1, ['#274c8f', '#7fb0ea', '#e6f1ff']],
  'TOI-700 b': [2, ['#5b3a2a', '#b98a62', '#e8cfae'], 0.15], 'TOI-700 c': [1, ['#2c6a72', '#86c9c4', '#eafaf4']], 'TOI-700 d': [2, ['#14467a', '#3f8a6b', '#ffffff'], 0.9], 'TOI-700 e': [2, ['#6b4a3a', '#a9805e', '#f3e6d4'], 0.45], 'LHS 3844 b': [2, ['#1d1b20', '#5d5660', '#8a8088'], 0],
};
const daEstrela = (t) => (t < 3800 ? ['#b3330f', '#ff8a4a', '#ffd9a8'] : t < 6150 ? ['#e8a24e', '#ffe3a8', '#fffaf0'] : ['#d8b878', '#fff3d6', '#ffffff']);
const caixa = document.createElement('dialog');
caixa.className = 'deperto';
caixa.setAttribute('aria-labelledby', 'dp-nome');
caixa.innerHTML = `<canvas aria-hidden="true"></canvas><button type="button" class="dp-sair">${L('Voltar ao Céu', 'Back to the Sky')}</button><section><div aria-live="polite"><p class="dp-apelido"></p><h2 id="dp-nome"></h2><p class="dp-historia"></p></div><dl class="dados"></dl><p class="miudo">${L('Ilustração. A cor e a superfície são imaginadas a partir do que se sabe do astro.', 'Illustration. Colour and surface are imagined from what is known about the object.')}</p></section><nav aria-label="${L('Estrela e planetas', 'Star and planets')}"></nav>`;
document.body.append(caixa);
const um = (s) => caixa.querySelector(s);
let astro = null;
um('.dp-sair').onclick = () => caixa.close();
caixa.onclose = () => astro?.parar();

function mostrar(m, i) {
  const p = m.planetas[i], nome = p ? `${m.nome} ${p.letra}` : m.nome, [apelido, historia] = L(HISTORIAS, INGLES)[nome];
  const [tipo, cores, nuvens] = p ? CORES[nome] : [0, daEstrela(m.temp)];
  const dados = p
    ? [[L('Um ano dura', 'One year lasts'), p.periodo ? duracao(p.periodo) : p.ano], [L('Tamanho', 'Size'), p.raio ? `${numero(p.raio, 1)} ${L('Terras', 'Earths')}` : p.tamanho], [L('Longe da estrela', 'Distance from the star'), p.eixo < 1 ? `${numero(p.eixo * 149.6, 1)} ${L('milhões de km', 'million km')}` : `${numero(p.eixo)} ${L('vezes a Terra do Sol', 'times Earth to Sun')}`]]
    : [[L('Temperatura', 'Temperature'), `${numero(m.temp)} K`], [L('Tamanho', 'Size'), `${numero(m.raio, 2)} ${L('do Sol', 'of the Sun')}`], [L('Distância', 'Distance'), `${numero(m.anos)} ${L('anos-luz', 'light-years')}`], [L('Planetas conhecidos aqui', 'Known planets here'), numero(m.planetas.length)]];
  caixa.classList.toggle('dp-esquerda', !p);
  um('#dp-nome').textContent = nome; um('.dp-apelido').textContent = apelido; um('.dp-historia').textContent = historia;
  um('.dados').innerHTML = dados.filter(([, v]) => v).map(([a, b]) => `<div><dt>${a}</dt><dd>${b}</dd></div>`).join('');
  [...um('nav').children].forEach((b, k) => b.setAttribute('aria-pressed', k === i + 1));
  astro ??= criarAstro(um('canvas'));
  astro.mostrar({ tipo, cores, nuvens, esquerda: !p });
}
export function verDePerto(m, i = -1) {
  um('nav').replaceChildren(...[m.nome, ...m.planetas.map((p) => `${m.nome} ${p.letra}`)].map((n, k) => { const b = document.createElement('button'); b.type = 'button'; b.textContent = n; b.onclick = () => { caixa.scrollTop = 0; mostrar(m, k - 1); }; return b; }));
  if (!caixa.open) caixa.showModal();
  caixa.scrollTop = 0;
  mostrar(m, i);
}
