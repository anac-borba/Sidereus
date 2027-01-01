import { investigar } from './luz.js';
self.onmessage = ({ data }) => {
  const { achado, limpa, espectro } = investigar(data, (parte) => self.postMessage({ parte }));
  self.postMessage({ achado, limpa: { tempo: Float64Array.from(limpa.tempo), fluxo: Float64Array.from(limpa.fluxo) }, espectro: { periodos: Float64Array.from(espectro.periodos), forca: espectro.forcas } });
};
