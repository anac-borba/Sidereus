const PASSO = 10 / 1440;
const mediana = (v) => { const o = Float64Array.from(v).sort(); return o.length ? (o[(o.length - 1) >> 1] + o[o.length >> 1]) / 2 : NaN; };
const ruido = (v) => { const m = mediana(v); return 1.4826 * mediana(v.map((x) => Math.abs(x - m))); };

export function simular({ periodo, razao, semente, inicio = 1325.3, dias = 27, ruido: r = 5e-4, variacao = 3e-3 }) {
  let s = semente;
  const sorte = () => (s = (s * 16807) % 2147483647) / 2147483647;
  const normal = () => Math.sqrt(-2 * Math.log(sorte())) * Math.cos(2 * Math.PI * sorte());
  const tempo = [], fluxo = [];
  const t0 = inicio + 0.3 * periodo, eixo = 4.2 * periodo ** (2 / 3);
  for (let t = inicio; t < inicio + dias; t += 2 / 1440) {
    if (Math.abs(t - inicio - dias / 2) < 0.6) continue;
    const fase = ((t - t0 + periodo / 2) % periodo + periodo) % periodo - periodo / 2;
    const z = Math.abs(fase) > periodo / 4 ? Infinity : Math.hypot(eixo * Math.sin(2 * Math.PI * fase / periodo), 0.2);
    const fundo = z < 1 - razao ? 1 : z < 1 + razao ? (1 + razao - z) / (2 * razao) : 0;
    const borda = z < 1 ? 1.1 - 0.25 * (1 - Math.sqrt(1 - z * z)) : 0.85;
    tempo.push(t);
    fluxo.push((1 - razao * razao * fundo * borda) * (1 + variacao * Math.sin(2 * Math.PI * t / 5.3)) + r * normal());
  }
  return { tempo, fluxo };
}

export function lerFits(memoria) {
  const visao = new DataView(memoria), letras = new TextDecoder('latin1');
  let lugar = 0;
  const cabecalho = () => {
    const c = {};
    for (;;) {
      if (lugar + 2880 > memoria.byteLength) throw new Error('fim inesperado');
      const bloco = letras.decode(new Uint8Array(memoria, lugar, 2880));
      lugar += 2880;
      for (let i = 0; i < 36; i++) {
        const linha = bloco.slice(i * 80, i * 80 + 80), chave = linha.slice(0, 8).trim();
        if (chave === 'END') return c;
        if (linha.slice(8, 10) !== '= ') continue;
        const texto = linha.slice(10), aspas = texto.match(/^\s*'([^']*)'/);
        c[chave] = aspas ? aspas[1].trim() : Number(texto.split('/')[0]);
      }
    }
  };
  const topo = cabecalho(), tab = cabecalho();
  if (tab.XTENSION !== 'BINTABLE') throw new Error('sem tabela de luz');
  const tamanho = { L: 1, B: 1, I: 2, J: 4, K: 8, E: 4, D: 8, A: 1 }, colunas = {};
  let desvio = 0;
  for (let i = 1; i <= tab.TFIELDS; i++) {
    const [, n, tipo] = String(tab[`TFORM${i}`]).match(/^(\d*)([A-Z])/);
    colunas[tab[`TTYPE${i}`]] = { desvio, tipo };
    desvio += (n === '' ? 1 : Number(n)) * tamanho[tipo];
  }
  const ler = (nome, linha) => {
    const c = colunas[nome], p = lugar + linha * tab.NAXIS1 + c.desvio;
    return c.tipo === 'D' ? visao.getFloat64(p) : c.tipo === 'E' ? visao.getFloat32(p) : visao.getInt32(p);
  };
  if (!colunas.TIME || !colunas.PDCSAP_FLUX || !colunas.QUALITY) throw new Error('não é uma curva de luz do TESS');
  const tempo = [], bruto = [];
  for (let i = 0; i < tab.NAXIS2; i++) {
    const t = ler('TIME', i), f = ler('PDCSAP_FLUX', i);
    if (Number.isFinite(t) && Number.isFinite(f) && !(ler('QUALITY', i) & 23231)) { tempo.push(t); bruto.push(f); }
  }
  if (tempo.length < 500) throw new Error('poucas medidas boas');
  const m = mediana(bruto);
  return { tempo, fluxo: bruto.map((x) => x / m), tic: topo.TICID, setor: topo.SECTOR, raio: Number.isFinite(topo.RADIUS) ? topo.RADIUS : null };
}

export function agrupar({ tempo, fluxo }) {
  const t = [], f = [];
  let caixa = -1, st = 0, sf = 0, n = 0;
  const fechar = () => { if (n) { t.push(st / n); f.push(sf / n); } };
  for (let i = 0; i < tempo.length; i++) {
    const c = Math.floor((tempo[i] - tempo[0]) / PASSO);
    if (c !== caixa) { fechar(); caixa = c; st = sf = n = 0; }
    st += tempo[i]; sf += fluxo[i]; n++;
  }
  fechar();
  return { tempo: t, fluxo: f };
}

function resolver(a, b) {
  const m = a.map((l, i) => [...l, b[i]]);
  for (let i = 0; i < 3; i++) {
    let p = i;
    for (let k = i + 1; k < 3; k++) if (Math.abs(m[k][i]) > Math.abs(m[p][i])) p = k;
    [m[i], m[p]] = [m[p], m[i]];
    if (Math.abs(m[i][i]) < 1e-12) return null;
    for (let k = 0; k < 3; k++) if (k !== i) { const q = m[k][i] / m[i][i]; for (let j = i; j < 4; j++) m[k][j] -= q * m[i][j]; }
  }
  return m.map((l, i) => l[3] / l[i]);
}

export function limpar({ tempo, fluxo }, fora = null) {
  const n = tempo.length, saida = new Float64Array(n);
  let inicio = 0;
  for (let i = 1; i <= n; i++) {
    if (i < n && tempo[i] - tempo[i - 1] < 0.5) continue;
    const t = tempo.slice(inicio, i), f = fluxo.slice(inicio, i), m = t.length;
    let suave = t.map((_, k) => mediana(f.slice(Math.max(0, k - 72), k + 73)));
    for (let volta = 0; volta < 4; volta++) {
      const resto = f.map((v, k) => v - suave[k]), s = ruido(resto);
      const uso = resto.map((v, k) => v > -2.5 * s && v < 3.5 * s && !(fora && fora(t[k])));
      suave = t.map((c, k) => {
        const a = [[0, 0, 0], [0, 0, 0], [0, 0, 0]], b = [0, 0, 0];
        for (let j = Math.max(0, k - 90); j < Math.min(m, k + 91); j++) {
          if (!uso[j]) continue;
          const x = (t[j] - c) / 0.65;
          if (Math.abs(x) >= 1) continue;
          const w = (1 - x * x) ** 2, v = [1, x, x * x];
          for (let p = 0; p < 3; p++) { b[p] += w * v[p] * f[j]; for (let q = 0; q < 3; q++) a[p][q] += w * v[p] * v[q]; }
        }
        return resolver(a, b)?.[0] ?? suave[k];
      });
    }
    for (let k = 0; k < m; k++) saida[inicio + k] = f[k] / suave[k];
    inicio = i;
  }
  return { tempo, fluxo: saida };
}

export function procurar({ tempo, fluxo }, avisar = () => {}) {
  const n = tempo.length, alcance = tempo[n - 1] - tempo[0], sigma = ruido(Array.from(fluxo));
  const maior = alcance / 2, menor = 0.5, periodos = [];
  const passo = 0.04 / alcance;
  for (let q = 1 / maior; q <= 1 / menor; q += passo * Math.min(1, 0.5 + 0.5 * (q * menor)) * 0.35) periodos.push(1 / q);
  const forca = new Float32Array(periodos.length), horas = [1, 1.5, 2, 3, 4, 6];
  let melhor = { forca: 0 };
  for (let k = 0; k < periodos.length; k++) {
    const p = periodos[k], caixas = Math.min(400, Math.max(40, Math.round(p / (PASSO * 1.5))));
    const soma = new Float64Array(caixas * 2 + 1), conta = new Float64Array(caixas * 2 + 1), s = new Float64Array(caixas), c = new Float64Array(caixas);
    for (let i = 0; i < n; i++) { const b = Math.floor((((tempo[i] - tempo[0]) / p) % 1) * caixas); s[b] += 1 - fluxo[i]; c[b]++; }
    for (let b = 0; b < caixas * 2; b++) { soma[b + 1] = soma[b] + s[b % caixas]; conta[b + 1] = conta[b] + c[b % caixas]; }
    for (const h of horas) {
      const d = h / 24;
      if (d > 0.2 * p || d > 0.12 * p ** (1 / 3) * 1.7) continue;
      const l = Math.max(1, Math.round(d / p * caixas));
      for (let b = 0; b < caixas; b++) {
        const q = conta[b + l] - conta[b];
        if (q * PASSO < 1.5 * d) continue;
        const queda = (soma[b + l] - soma[b]) / q, v = queda * Math.sqrt(q) / sigma;
        if (v > forca[k]) { forca[k] = v; if (v > melhor.forca) melhor = { forca: v, periodo: p, t0: tempo[0] + (b + l / 2) / caixas * p, duracao: l / caixas * p, queda }; }
      }
    }
    if (k % 200 === 0) avisar(k / periodos.length);
  }
  avisar(1);
  return { ...melhor, periodos, forcas: forca };
}

export function refinar(curva, achado) {
  let melhor = { ...achado, forca: 0 };
  const { tempo, fluxo } = curva, alcance = tempo[tempo.length - 1] - tempo[0], sigma = ruido(Array.from(fluxo));
  const folga = achado.duracao * achado.periodo / alcance;
  for (let i = -60; i <= 60; i++) {
    const p = achado.periodo + folga * i / 60;
    for (let j = -12; j <= 12; j++) {
      const meio = achado.t0 + achado.duracao * j / 24;
      for (const e of [0.7, 0.85, 1, 1.2]) {
        const d = achado.duracao * e;
        let s = 0, q = 0;
        for (let k = 0; k < tempo.length; k++) {
          const x = ((tempo[k] - meio + p / 2) % p + p) % p - p / 2;
          if (Math.abs(x) < d / 2) { s += 1 - fluxo[k]; q++; }
        }
        const v = q > 2 ? s / Math.sqrt(q) / sigma : 0;
        if (v > melhor.forca) melhor = { ...melhor, forca: v, periodo: p, t0: meio, duracao: d, queda: s / q };
      }
    }
  }
  const visitas = new Map();
  for (const t of tempo) { const k = Math.round((t - melhor.t0) / melhor.periodo); if (Math.abs(t - melhor.t0 - k * melhor.periodo) < melhor.duracao / 2) visitas.set(k, (visitas.get(k) ?? 0) + 1); }
  melhor.quedas = [...visitas.values()].filter((v) => v * PASSO > 0.5 * melhor.duracao).length;
  return melhor;
}

export function investigar(bruta, avisar) {
  const grossa = agrupar(bruta), limpa = limpar(grossa), achado = procurar(limpa, avisar);
  if (achado.forca < 7) return { achado: null, limpa, espectro: achado };
  const dentro = (a) => (t) => Math.abs(((t - a.t0 + a.periodo / 2) % a.periodo + a.periodo) % a.periodo - a.periodo / 2) < 0.8 * a.duracao;
  const final = limpar(grossa, dentro(achado));
  let melhor = refinar(final, achado);
  for (const d of [2, 3]) {
    if (melhor.periodo / d < 0.5) continue;
    const outro = refinar(final, { ...achado, periodo: achado.periodo / d });
    if (outro.quedas > melhor.quedas && outro.forca > 1.1 * melhor.forca) melhor = outro;
  }
  return { achado: melhor.forca >= 8.5 && melhor.quedas >= 2 ? melhor : null, limpa: final, espectro: achado };
}
