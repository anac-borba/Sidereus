import { en, L, local, trazer } from './lingua.js';

export const mundos = [
  { nome: 'TOI-700', ra: 97.096, dec: -65.579, temp: 3459, raio: 0.41, anos: 101.5, planetas: [
    { letra: 'b', periodo: 9.97722, raio: 0.96, eixo: 0.0678 },
    { letra: 'c', periodo: 16.05110, raio: 2.54, eixo: 0.0931 },
    { letra: 'e', periodo: 27.81012, raio: 0.92, eixo: 0.1336 },
    { letra: 'd', periodo: 37.42346, raio: 1.15, eixo: 0.1642 },
  ] },
  { nome: 'Pi Mensae', ra: 84.299, dec: -80.465, temp: 5998, raio: 1.19, anos: 59.6, planetas: [
    { letra: 'c', periodo: 6.26782, raio: 2.11, eixo: 0.069 },
  ] },
  { nome: 'WASP-18', ra: 24.354, dec: -45.678, temp: 6432, raio: 1.319, anos: 402.7, planetas: [
    { letra: 'b', periodo: 0.94145, raio: 13.9, eixo: 0.0202 },
  ] },
  { nome: 'WASP-121', ra: 107.6, dec: -39.097, temp: 6628, raio: 1.461, anos: 880.3, planetas: [
    { letra: 'b', periodo: 1.27493, raio: 19.53, eixo: 0.0257 },
  ] },
  { nome: 'LHS 3844', ra: 340.496, dec: -69.172, temp: 3080, raio: 0.189, anos: 48.5, planetas: [
    { letra: 'b', periodo: 0.46293, raio: 1.29, eixo: 0.0062 },
  ] },
];
export const fotografados = [
  { nome: '59 Virginis', ra: 199.194, dec: 9.424, temp: 6200, raio: 1.35, anos: 57, planetas: [{ letra: 'b', eixo: 43.5 }] },
];
export const numero = (v, casas = 0) => v.toLocaleString(local, { minimumFractionDigits: casas, maximumFractionDigits: casas });
export function duracao(dias) {
  if (dias < 1) return `${numero(dias * 24)} ${L('horas', 'hours')}`;
  if (dias < 2) { const h = Math.round((dias - 1) * 24); return en ? `1 day and ${h} ${h === 1 ? 'hour' : 'hours'}` : `1 dia e ${h} ${h === 1 ? 'hora' : 'horas'}`; }
  const casas = dias < 10 && Math.abs(dias - Math.round(dias)) > 0.05 ? 1 : 0;
  return `${numero(dias, casas)} ${L('dias', 'days')}`;
}
export function corDaEstrela(t) {
  if (t < 3800) return '#e7a876';
  if (t < 5200) return '#ffd29a';
  if (t < 6200) return '#fff1bd';
  if (t < 7500) return '#fbf8ee';
  return '#dbe7ff';
}
export async function pegar(nome) {
  try { const r = await trazer(`resultados/${nome}`); return r.ok ? await r.text() : null; } catch { return null; }
}
export const tom = (nome) => getComputedStyle(document.body).getPropertyValue(`--${nome}`).trim();
