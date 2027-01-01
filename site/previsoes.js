import { pegar } from './mundos.js';
const por = (id) => document.getElementById(id);
const livro = (await pegar('previsoes.jsonl') ?? '').split('\n').filter(Boolean).map((l) => ({ texto: l, ...JSON.parse(l) }));
if (!livro.length) por('estado').textContent = 'Nenhuma previsão publicada ainda. As primeiras saem depois que o reencontro com planetas conhecidos passar.';
else {
  let anterior = '0'.repeat(64), intactos = true;
  for (const f of livro) {
    const cru = f.texto.slice(f.texto.indexOf('"previsao":') + 11, -1);
    const h = [...new Uint8Array(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(anterior + cru)))].map((b) => b.toString(16).padStart(2, '0')).join('');
    intactos &&= h === f.lacre && f.anterior === anterior; anterior = f.lacre;
  }
  por('estado').textContent = intactos ? `${livro.length} previsões, todas com o lacre intacto. Seu navegador acabou de conferir.` : 'Um lacre não confere. Alguma previsão foi alterada.';
  const data = new Intl.DateTimeFormat('pt-BR', { dateStyle: 'long', timeStyle: 'short' }), agora = Date.now();
  const quedas = livro.flatMap(({ previsao: p }) => p.quedas.filter((q) => q.util).map((q) => ({ ...q, tic: p.tic, nome: p.nome, hora: Date.parse(q.meio_utc) }))).sort((a, b) => a.hora - b.hora);
  por('lista').innerHTML = quedas.map((q) => `<li><strong>${q.nome ?? `TIC ${Number(q.tic)}`}</strong><span>A luz cai em ${data.format(q.hora)}, com erro de ${Math.max(1, Math.round(q.erro_horas * 60))} minutos.</span><span>${q.hora > agora ? 'Lacrada, aguardando' : 'Aconteceu, falta conferir'}</span></li>`).join('');
}
