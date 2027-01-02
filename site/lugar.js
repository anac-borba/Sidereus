import { L, trazer } from './lingua.js';

const caixa = document.createElement('dialog');
caixa.className = 'lugar';
caixa.setAttribute('aria-labelledby', 'lg-titulo');
caixa.innerHTML = `<form><h2 id="lg-titulo">${L('De onde você está olhando?', 'Where Are You Looking From?')}</h2><button type="button" id="lg-aqui">${L('Usar minha localização', 'Use My Location')}</button><label for="lg-cidade">${L('Ou escreva a cidade', 'Or type a city')}</label><input type="search" id="lg-cidade" list="lg-lista" autocomplete="off"><datalist id="lg-lista"></datalist><p role="status" id="lg-aviso"></p><div><button>${L('Ver o céu daqui', 'Show this sky')}</button><button type="button" id="lg-sair">${L('Cancelar', 'Cancel')}</button></div><p class="miudo">${L('A localização fica só no seu aparelho. Cidades: GeoNames.', 'Your location stays on your device. Cities: GeoNames.')}</p></form>`;
document.body.append(caixa);
const por = (id) => caixa.querySelector(`#${id}`), simples = (t) => t.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().trim();
const CHAVE = 'sidereus-lugar', PADRAO = { nome: 'Goiânia', lat: -16.69, lon: -49.26, fuso: 'America/Sao_Paulo' };
let cidades = null, avisar = () => {};

export function lugarGuardado() {
  try { const l = JSON.parse(localStorage.getItem(CHAVE)); return l && Number.isFinite(l.lat) && Number.isFinite(l.lon) ? l : PADRAO; } catch { return PADRAO; }
}
function escolher(lugar) {
  try { localStorage.setItem(CHAVE, JSON.stringify(lugar)); } catch {}
  caixa.close(); avisar(lugar);
}
export async function mudarLugar(quando) {
  avisar = quando; por('lg-aviso').textContent = ''; por('lg-cidade').value = ''; caixa.showModal();
  if (!cidades) {
    cidades = await (await trazer('dados/cidades.json')).json();
    por('lg-lista').replaceChildren(...Object.keys(cidades).map((n) => { const o = document.createElement('option'); o.value = n; return o; }));
  }
}
por('lg-sair').onclick = () => caixa.close();
por('lg-aqui').onclick = () => {
  por('lg-aviso').textContent = L('Procurando…', 'Locating…');
  const falhou = () => { por('lg-aviso').textContent = L('O navegador não informou a localização. Escreva a cidade.', 'The browser did not share a location. Type a city instead.'); por('lg-cidade').focus(); };
  if (!navigator.geolocation) return falhou();
  navigator.geolocation.getCurrentPosition(({ coords: c }) => escolher({ nome: L('sua localização', 'your location'), lat: Math.round(c.latitude * 100) / 100, lon: Math.round(c.longitude * 100) / 100, fuso: null }), falhou, { timeout: 9000, maximumAge: 6e5 });
};
caixa.querySelector('form').onsubmit = (e) => {
  e.preventDefault();
  const q = simples(por('lg-cidade').value), nomes = Object.keys(cidades ?? {}), achadas = q ? nomes.filter((n) => simples(n) === q || simples(n.split(',')[0]) === q) : [];
  if (achadas.length === 1) { const [lat, lon, fuso] = cidades[achadas[0]]; return escolher({ nome: achadas[0].split(',')[0], lat, lon, fuso }); }
  por('lg-aviso').textContent = achadas.length ? L(`Há mais de uma: ${achadas.slice(0, 5).join('; ')}.`, `More than one match: ${achadas.slice(0, 5).join('; ')}.`) : L('Não encontrei essa cidade. Tente uma maior, perto de você.', 'City not found. Try a larger one nearby.');
};
