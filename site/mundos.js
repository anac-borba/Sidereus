export const mundos = [
  { nome: 'TOI-700', ra: 97.096, dec: -65.579, temp: 3459, raio: 0.421, anos: 101.4, fonte: 'Gilbert e colegas, 2023', planetas: [
    { letra: 'b', periodo: 9.977, raio: 0.914, eixo: 0.0677 }, { letra: 'c', periodo: 16.051, raio: 2.6, eixo: 0.0929 },
    { letra: 'e', periodo: 27.81, raio: 0.953, eixo: 0.134 }, { letra: 'd', periodo: 37.424, raio: 1.073, eixo: 0.1633 }] },
  { nome: 'Pi Mensae', ra: 84.291, dec: -80.469, temp: 5870, raio: 1.1, anos: 59.7, fonte: 'Gandolfi e colegas, 2018', planetas: [{ letra: 'c', periodo: 6.2679, raio: 2.06, eixo: 0.0684 }] },
  { nome: 'WASP-18', ra: 24.354, dec: -45.678, temp: 6400, raio: 1.23, anos: 403, fonte: 'Shporer e colegas, 2019', planetas: [{ letra: 'b', periodo: 0.94145, raio: 13.4, eixo: 0.0204 }] },
  { nome: 'WASP-121', ra: 107.6, dec: -39.097, temp: 6460, raio: 1.458, anos: 880, fonte: 'Delrez e colegas, 2016', planetas: [{ letra: 'b', periodo: 1.27493, raio: 20.9, eixo: 0.0254 }] },
  { nome: 'LHS 3844', ra: 340.49, dec: -69.172, temp: 3036, raio: 0.189, anos: 48.6, fonte: 'Vanderspek e colegas, 2019', planetas: [{ letra: 'b', periodo: 0.46293, raio: 1.3, eixo: 0.0062 }] },
];
export const numero = (v, casas = 0) => v.toLocaleString('pt-BR', { minimumFractionDigits: casas, maximumFractionDigits: casas });
export function duracao(dias) {
  if (dias < 1) return `${numero(dias * 24)} horas`;
  if (dias < 2) { const h = Math.round((dias - 1) * 24); return `1 dia e ${h} ${h === 1 ? 'hora' : 'horas'}`; }
  const casas = dias < 10 && Math.abs(dias - Math.round(dias)) > 0.05 ? 1 : 0;
  return `${numero(dias, casas)} dias`;
}
export function corDaEstrela(t) {
  if (t < 3800) return '#ffb585';
  if (t < 5200) return '#ffd29a';
  if (t < 6200) return '#fff1bd';
  if (t < 7500) return '#fbf8ee';
  return '#dbe7ff';
}
export async function pegar(nome) {
  try { const r = await fetch(`resultados/${nome}`); return r.ok ? await r.text() : null; } catch { return null; }
}
