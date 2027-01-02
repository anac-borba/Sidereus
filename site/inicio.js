import { L } from './lingua.js';
import { mundos, numero, pegar, tom } from './mundos.js';
import { contar } from './viagem.js';
import { criarVoo } from './voo.js';

const por = (id) => document.getElementById(id);
const calmo = matchMedia('(prefers-reduced-motion:reduce)').matches;
const prende = (v) => Math.min(1, Math.max(0, v));
const suave = (v) => v * v * (3 - 2 * v);
const trecho = (v, a, b) => suave(prende((v - a) / (b - a)));
const andou = (e) => { const r = e.getBoundingClientRect(); return prende(-r.top / (r.height - innerHeight)); };
const VENUS = { x: 0.6206, y: 0.2741 };
const sol = por('sol'), janela = document.querySelector('.janela'), foto = janela.querySelector('img'), legenda = janela.querySelector('div');
let pontos = null;

function camera() {
  const l = innerWidth, a = innerHeight, fino = l < 700, k = calmo ? 0 : andou(por('zoom')), z = trecho(k, 0.08, 0.72);
  const lado = Math.min(a * 1.16, l * 1.25), escala = (fino ? 5 : 4.2) ** (1 - z);
  const fimX = l * (fino ? 0.5 : 0.68) + (VENUS.x - 0.5) * lado, fimY = a * (fino ? 0.34 : 0.44) + (VENUS.y - 0.5) * lado;
  const x = l * (fino ? 0.62 : 0.7) * (1 - z) + fimX * z, y = a * 0.34 * (1 - z) + fimY * z;
  sol.style.width = `${lado}px`;
  sol.style.transform = `translate(${x - VENUS.x * lado * escala}px,${y - VENUS.y * lado * escala}px) scale(${escala})`;
  if (calmo) return;
  por('fala-1').style.opacity = 1 - trecho(k, 0.1, 0.3);
  por('fala-2').style.opacity = trecho(k, 0.68, 0.84);
}
function abertura() {
  if (calmo) return;
  const a = innerHeight, k = trecho(a * 0.8 - por('travessia').getBoundingClientRect().top, 0, a * 1.1), m = 1 - k;
  janela.style.clipPath = `inset(${m * 16}% ${m * 26}% ${m * 16}% ${m * 26}%)`;
  foto.style.transform = `scale(${1 + m * 0.25})`;
  legenda.style.opacity = trecho(k, 0.8, 1);
}
function curva() {
  if (!pontos) return;
  const tela = por('curva'), e = devicePixelRatio || 1, l = tela.clientWidth, a = tela.clientHeight, g = tela.getContext('2d'), k = calmo ? 1 : prende(andou(por('medida')) * 1.3);
  tela.width = l * e; tela.height = a * e; g.scale(e, e);
  const fundo = Math.min(...pontos.map((p) => p[1])), h = pontos.at(-1)[0], r = l < 700 ? 2.6 : 4.5;
  g.fillStyle = tom('tinta');
  pontos.forEach(([t, q], i) => {
    const s = prende(k * (pontos.length + 6) - i);
    if (!s) return;
    g.globalAlpha = s; g.beginPath(); g.arc((t + h) / (2 * h) * (l - 2 * r) + r, 16 + q / fundo * (a - 40) + (1 - s) * 14, r, 0, 7); g.fill();
  });
}
let pedido = 0;
const quadro = () => { pedido = 0; camera(); abertura(); curva(); };
const pedir = () => { pedido ||= requestAnimationFrame(quadro); };
addEventListener('scroll', pedir, { passive: true });
addEventListener('resize', pedir);
quadro();

const cena = por('viagem');
if (calmo) cena.hidden = true;
else {
  let voar = null, pedindo = 0, perto = false;
  const voo = (agora) => {
    const k = andou(cena), p = prende((k - 0.06) / 0.84);
    contar(voar(p, agora), por('voo-dist'), por('voo-ano'));
    por('voo-1').style.opacity = 1 - trecho(k, 0.03, 0.12); por('voo-2').style.opacity = trecho(k, 0.9, 0.97); por('voo-2').style.pointerEvents = k > 0.93 ? 'auto' : 'none';
    cena.querySelector('.vg-conta').style.opacity = trecho(k, 0.1, 0.18) * (1 - trecho(k, 0.84, 0.9));
    if (perto) pedindo = requestAnimationFrame(voo);
  };
  new IntersectionObserver(async ([v]) => { perto = v.isIntersecting; cancelAnimationFrame(pedindo); if (!perto) return; voar ??= await criarVoo(por('voo'), por('voo-ceu'), mundos[0]); if (perto) pedindo = requestAnimationFrame(voo); }, { rootMargin: '60% 0px' }).observe(cena);
}
const ler = async (nome) => JSON.parse(await pegar(nome) ?? 'null');
const [estrela, varredura, modelo] = await Promise.all(['estrelas/22529346.json', 'varredura.json', 'modelo.json'].map(ler));
if (estrela) { pontos = estrela.dobrada; por('funda').textContent = `${numero(estrela.sinal.profundidade * 100, 1)}%`; pedir(); } else por('medida').hidden = true;
if (varredura) { por('n-lidas').textContent = numero(varredura.funil.lidas); por('n-sinais').textContent = numero(varredura.candidatos.filter((c) => c.outros_setores?.conferencia?.resistiu && !c.ja_vista).length); }
if (modelo) por('n-precisao').textContent = `${numero(modelo.modelo.precisao * 100)}%`;
