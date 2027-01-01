let contexto = null, parar = null;
const mediana = (v) => { const o = [...v].sort((a, b) => a - b); return o[o.length >> 1]; };

export function tocar(valores, segundos, aoAndar, aoFim) {
  parar?.();
  contexto ??= new AudioContext();
  contexto.resume();
  const ordem = [...valores].sort((a, b) => a - b), baixo = ordem[Math.floor(ordem.length * 0.004)], meio = mediana(valores), alcance = Math.max(meio - baixo, 1e-9);
  const passos = Math.min(valores.length, 700), notas = new Float32Array(passos);
  for (let i = 0; i < passos; i++) { const v = valores[Math.floor(i / passos * valores.length)]; notas[i] = 392 * 2 ** (1.6 * Math.max(-1, Math.min(0.6, (v - meio) / alcance))); }
  const agora = contexto.currentTime + 0.05, volume = contexto.createGain(), filtro = contexto.createBiquadFilter();
  filtro.type = 'lowpass'; filtro.frequency.value = 1800;
  volume.gain.setValueAtTime(0, agora); volume.gain.linearRampToValueAtTime(0.16, agora + 0.25); volume.gain.setValueAtTime(0.16, agora + segundos - 0.3); volume.gain.linearRampToValueAtTime(0, agora + segundos);
  const fontes = [[1, 'triangle', 1], [0.5, 'sine', 0.7]].map(([razao, tipo, forca]) => {
    const o = contexto.createOscillator(), f = contexto.createGain();
    o.type = tipo; f.gain.value = forca; o.frequency.setValueCurveAtTime(notas.map((n) => n * razao), agora, segundos);
    o.connect(f).connect(filtro); o.start(agora); o.stop(agora + segundos); return o;
  });
  filtro.connect(volume).connect(contexto.destination);
  let pedido = 0;
  const andar = () => { aoAndar(Math.max(0, Math.min(1, (contexto.currentTime - agora) / segundos))); pedido = requestAnimationFrame(andar); };
  andar();
  parar = () => { parar = null; cancelAnimationFrame(pedido); fontes.forEach((o) => { o.onended = null; try { o.stop(); } catch {} }); volume.disconnect(); aoFim(); };
  fontes[0].onended = () => parar?.();
  return () => parar?.();
}
