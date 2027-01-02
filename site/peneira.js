import { programa } from './ceufoto.js';

const PONTOS = `attribute vec4 p;attribute vec3 c;uniform vec2 alvo;uniform float vivos,zoom,e,pisca;varying vec4 cor;
void main(){float v=smoothstep(vivos*1.0+2.,vivos-1.,p.z);vec2 q=(p.xy-alvo)*zoom+alvo*(1.-smoothstep(1.,30.,zoom));gl_Position=vec4(q,0.,1.);
float ultimo=step(p.z,.5);gl_PointSize=e*(p.w*(.55+.75*v)+ultimo*min(zoom*4.,260.)*smoothstep(1.,6.,zoom));cor=vec4(c,max(mix(.10/sqrt(zoom),.72+.28*sin(pisca+p.z*1.7),v),ultimo*smoothstep(1.,4.,zoom)));}`;
const LUZ = 'precision mediump float;varying vec4 cor;void main(){float d=length(gl_PointCoord-.5)*2.;float a=smoothstep(1.,.25,d);gl_FragColor=vec4(mix(cor.rgb,vec3(1.),smoothstep(.6,0.,d))*a*cor.a,a*cor.a);}';
const TONS = [[0.71, 0.81, 1], [1, 1, 1], [1, 0.92, 0.77], [1, 0.77, 0.56]];

export function criarPeneira(tela, total) {
  const gl = tela.getContext('webgl', { alpha: true, premultipliedAlpha: true });
  if (!gl) return null;
  const p = programa(gl, PONTOS, LUZ), dados = new Float32Array(total * 7);
  let semente = 2027;
  const sorte = () => { semente = (semente * 1664525 + 1013904223) >>> 0; return semente / 4294967296; };
  for (let i = 0; i < total; i++) dados.set([i ? sorte() * 2 - 1 : 0.28, i ? sorte() * 2 - 1 : 0.12, i, 1.8 + sorte() ** 9 * 4, ...TONS[i ? Math.floor(sorte() * 4) : 3]], i * 7);
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, dados, gl.STATIC_DRAW);
  for (const [n, q, o] of [['p', 4, 0], ['c', 3, 16]]) { const a = gl.getAttribLocation(p, n); gl.enableVertexAttribArray(a); gl.vertexAttribPointer(a, q, gl.FLOAT, false, 28, o); }
  const u = Object.fromEntries(['alvo', 'vivos', 'zoom', 'e', 'pisca'].map((n) => [n, gl.getUniformLocation(p, n)]));
  gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA); gl.uniform2f(u.alvo, 0.28, 0.12);
  return (vivos, zoom, agora) => {
    const e = Math.min(devicePixelRatio || 1, 2), l = Math.round(tela.clientWidth * e), a = Math.round(tela.clientHeight * e);
    if (tela.width !== l || tela.height !== a) { tela.width = l; tela.height = a; gl.viewport(0, 0, l, a); }
    gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT);
    gl.uniform1f(u.vivos, vivos); gl.uniform1f(u.zoom, zoom); gl.uniform1f(u.e, e); gl.uniform1f(u.pisca, agora / 900);
    gl.drawArrays(gl.POINTS, 0, total);
  };
}
