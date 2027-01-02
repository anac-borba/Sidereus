import { verDePerto } from './deperto.js';
import { L } from './lingua.js';
import { numero } from './mundos.js';
import { criarVoo } from './voo.js';

const TEMPO = 13000;
const caixa = document.createElement('dialog');
caixa.className = 'viagem';
caixa.setAttribute('aria-labelledby', 'vg-nome');
caixa.innerHTML = `<canvas aria-hidden="true"></canvas><canvas aria-hidden="true"></canvas><p id="vg-nome"></p><div class="vg-conta"><strong id="vg-dist"></strong><span id="vg-ano"></span></div><button type="button" class="leve">${L('Pular', 'Skip')}</button>`;
document.body.append(caixa);
const [fundo, tela] = caixa.querySelectorAll('canvas'), por = (id) => caixa.querySelector(`#${id}`);
let pedido = 0, chegar = () => {};
caixa.querySelector('button').onclick = () => chegar();
caixa.onclose = () => cancelAnimationFrame(pedido);

export function contar(anos, onde, quando) {
  const ano = new Date().getFullYear();
  onde.textContent = L(`${numero(anos, anos < 10 ? 1 : 0)} anos-luz da Terra`, `${numero(anos, anos < 10 ? 1 : 0)} light-years from Earth`);
  quando.textContent = L(`Quem olhasse para a Terra daqui veria o ano de ${Math.round(ano - anos)}.`, `Anyone looking at Earth from here would see the year ${Math.round(ano - anos)}.`);
}
export async function viajar(m, depois = () => verDePerto(m)) {
  if (matchMedia('(prefers-reduced-motion: reduce)').matches) return depois();
  por('vg-nome').textContent = L(`Viagem até ${m.nome}`, `Journey to ${m.nome}`);
  contar(0, por('vg-dist'), por('vg-ano'));
  chegar = () => { chegar = () => {}; caixa.close(); depois(); };
  caixa.showModal();
  const voar = await criarVoo(tela, fundo, m), inicio = performance.now();
  if (!caixa.open) return;
  const quadro = (agora) => {
    const p = Math.min(1, Math.max(0, (agora - inicio) / TEMPO));
    contar(voar(p, agora), por('vg-dist'), por('vg-ano'));
    if (p < 1) pedido = requestAnimationFrame(quadro); else chegar();
  };
  pedido = requestAnimationFrame(quadro);
}
