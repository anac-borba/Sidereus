import { criarAstro } from './astro.js';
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
const CORES = {
  '59 Virginis b': [1, ['#8f2f5c', '#e58fb0', '#ffd3df']], 'WASP-121 b': [1, ['#7a1b0c', '#ff7a2e', '#ffe3a0']], 'WASP-18 b': [1, ['#5a1420', '#c8452f', '#ffb98a']], 'Pi Mensae c': [1, ['#274c8f', '#7fb0ea', '#e6f1ff']],
  'TOI-700 b': [2, ['#5b3a2a', '#b98a62', '#e8cfae'], 0.15], 'TOI-700 c': [1, ['#2c6a72', '#86c9c4', '#eafaf4']], 'TOI-700 d': [2, ['#14467a', '#3f8a6b', '#ffffff'], 0.9], 'TOI-700 e': [2, ['#6b4a3a', '#a9805e', '#f3e6d4'], 0.45], 'LHS 3844 b': [2, ['#1d1b20', '#5d5660', '#8a8088'], 0],
};
const daEstrela = (t) => (t < 3800 ? ['#b3330f', '#ff8a4a', '#ffd9a8'] : t < 6150 ? ['#e8a24e', '#ffe3a8', '#fffaf0'] : ['#d8b878', '#fff3d6', '#ffffff']);
const caixa = document.createElement('dialog');
caixa.className = 'deperto';
caixa.setAttribute('aria-labelledby', 'dp-nome');
caixa.innerHTML = '<canvas aria-hidden="true"></canvas><button type="button" class="dp-sair">Voltar ao Céu</button><section><div aria-live="polite"><p class="dp-apelido"></p><h2 id="dp-nome"></h2><p class="dp-historia"></p></div><dl class="dados"></dl><p class="miudo">Ilustração. A cor e a superfície são imaginadas a partir do que se sabe do astro.</p></section><nav aria-label="Estrela e planetas"></nav>';
document.body.append(caixa);
const um = (s) => caixa.querySelector(s);
let astro = null;
um('.dp-sair').onclick = () => caixa.close();
caixa.onclose = () => astro?.parar();

function mostrar(m, i) {
  const p = m.planetas[i], nome = p ? `${m.nome} ${p.letra}` : m.nome, [apelido, historia] = HISTORIAS[nome];
  const [tipo, cores, nuvens] = p ? CORES[nome] : [0, daEstrela(m.temp)];
  const dados = p
    ? [['Um ano dura', p.periodo ? duracao(p.periodo) : p.ano], ['Tamanho', p.raio ? `${numero(p.raio, 1)} Terras` : p.tamanho], ['Longe da estrela', p.eixo < 1 ? `${numero(p.eixo * 149.6, 1)} milhões de km` : `${numero(p.eixo)} vezes a Terra do Sol`]]
    : [['Temperatura', `${numero(m.temp)} K`], ['Tamanho', `${numero(m.raio, 2)} do Sol`], ['Distância', `${numero(m.anos)} anos-luz`], ['Planetas conhecidos aqui', numero(m.planetas.length)]];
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
