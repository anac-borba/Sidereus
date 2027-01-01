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
  por('estado').textContent = intactos ? `${livro.length} estrelas, ${livro.reduce((s, f) => s + f.previsao.quedas.length, 0)} quedas previstas, lacres intactos. Seu navegador acabou de conferir.` : 'Um lacre não confere. Alguma previsão foi alterada.';
  const data = new Intl.DateTimeFormat('pt-BR', { dateStyle: 'long', timeStyle: 'short' }), agora = Date.now();
  const quedas = livro.flatMap(({ previsao: p }) => p.quedas.filter((q) => q.util).map((q) => ({ ...q, tic: p.tic, nome: p.nome?.replace('pi Men', 'Pi Mensae'), hora: Date.parse(q.meio_utc) }))).sort((a, b) => a.hora - b.hora);
  const futuras = quedas.filter((q) => q.hora > agora), passadas = quedas.filter((q) => q.hora <= agora).reverse();
  const escrever = (lista) => { por('lista').innerHTML = lista.map((q) => `<li><strong><a href="estrela.html?tic=${Number(q.tic)}">${q.nome ?? `TIC ${Number(q.tic)}`}</a></strong><span>A luz cai em ${data.format(q.hora)}, com margem de ${Math.max(1, Math.ceil(q.erro_horas * 60))} min.</span><span>${q.hora > agora ? 'Lacrada, aguardando' : 'Aconteceu, falta conferir'}</span></li>`).join(''); };
  escrever([...futuras.slice(0, 10), ...passadas.slice(0, 4)]);
  if (quedas.length > 14) { por('mais').hidden = false; por('mais').textContent = `Ver as ${quedas.length} quedas`; por('mais').onclick = () => { escrever([...futuras, ...passadas]); por('mais').hidden = true; }; }
}
