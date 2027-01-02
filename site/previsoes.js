import { L, local } from './lingua.js';
import { corDaEstrela, numero, pegar } from './mundos.js';
import { orbitar } from './orbita.js';
const por = (id) => document.getElementById(id);
const livro = (await pegar('previsoes.jsonl') ?? '').split('\n').filter(Boolean).map((l) => ({ texto: l, ...JSON.parse(l) }));
const quedasVistas = JSON.parse(await pegar('conferidas.json') ?? '{"quedas":[]}').quedas;
const respostas = new Map(quedasVistas.map((q) => [`${q.lacre}${q.orbita}`, q]));
const acertos = quedasVistas.filter((q) => q.estado === 'acertou').length, erros = quedasVistas.filter((q) => q.estado === 'errou').length;
const placar = acertos + erros ? L(`${acertos} de ${acertos + erros} previsões conferidas estavam certas. `, `${acertos} of ${acertos + erros} checked predictions were right. `) : '';
function julgamento(r) {
  const minutos = r?.diferenca_minutos === undefined ? '' : `${numero(Math.abs(r.diferenca_minutos), 1)} min`;
  return {
    acertou: L(`Acertou, com ${minutos} de diferença`, `Right, off by ${minutos}`), errou: L(`Errou por ${minutos}`, `Wrong by ${minutos}`),
    sem_observacao: L('O TESS não olhava para ela neste dia', 'TESS was not watching it that day'), sem_medida: L('O TESS estava em pausa nesta hora', 'TESS was paused at that time'),
  }[r?.estado] ?? L('Aconteceu, aguardando os dados do TESS', 'It happened, waiting for TESS data');
}
if (!livro.length) por('estado').textContent = L('Nenhuma previsão publicada ainda.', 'No predictions published yet.');
else {
  let anterior = '0'.repeat(64), intactos = true;
  for (const f of livro) {
    const cru = f.texto.slice(f.texto.indexOf('"previsao":') + 11, -1);
    const h = [...new Uint8Array(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(anterior + cru)))].map((b) => b.toString(16).padStart(2, '0')).join('');
    intactos &&= h === f.lacre && f.anterior === anterior; anterior = f.lacre;
  }
  por('estado').textContent = intactos ? `${placar}${L(`${livro.reduce((s, f) => s + f.previsao.quedas.length, 0)} quedas previstas, lacres intactos. Seu navegador acabou de conferir.`, `${livro.reduce((s, f) => s + f.previsao.quedas.length, 0)} predicted dips, seals intact. Your browser just checked them.`)}` : L('Um lacre não confere. Alguma previsão foi alterada.', 'A seal does not match. Some prediction was altered.');
  const data = new Intl.DateTimeFormat(local, { dateStyle: 'long', timeStyle: 'short' }), agora = Date.now();
  const quedas = livro.flatMap(({ previsao: p, lacre }) => p.quedas.filter((q) => q.util).map((q) => ({ ...q, resposta: respostas.get(`${lacre}${q.orbita}`), tic: p.tic, nome: p.nome?.replace('pi Men', 'Pi Mensae'), hora: Date.parse(q.meio_utc) }))).sort((a, b) => a.hora - b.hora);
  const futuras = quedas.filter((q) => q.hora > agora), passadas = quedas.filter((q) => q.hora <= agora).reverse();
  const escrever = (lista) => { por('lista').innerHTML = lista.map((q) => `<li><strong><a href="estrela.html?tic=${Number(q.tic)}">${q.nome ?? `TIC ${Number(q.tic)}`}</a></strong><span>${L('A luz cai em', 'The light dips on')} ${data.format(q.hora)}, ${L('com margem de', 'give or take')} ${Math.max(1, Math.ceil(q.erro_horas * 60))} min.</span><span>${q.hora > agora ? L('Lacrada, aguardando', 'Sealed, waiting') : julgamento(q.resposta)}</span></li>`).join(''); };
  const proxima = futuras.find((q) => q.nome), ficha = proxima && JSON.parse(await pegar(`estrelas/${Number(proxima.tic)}.json`) ?? 'null');
  if (ficha) { por('px-nome').textContent = proxima.nome ?? `TIC ${Number(proxima.tic)}`; orbitar({ hora: proxima.hora, periodo: ficha.sinal.periodo * 864e5, razao: Math.sqrt(ficha.sinal.profundidade), cor: corDaEstrela(ficha.temperatura) }); }
  escrever([...futuras.slice(0, 10), ...passadas.slice(0, 4)]);
  if (quedas.length > 14) { por('mais').hidden = false; por('mais').textContent = L(`Ver as ${quedas.length} quedas`, `See all ${quedas.length} dips`); por('mais').onclick = () => { escrever([...futuras, ...passadas]); por('mais').hidden = true; }; }
}
