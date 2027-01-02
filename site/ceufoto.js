const VERTICE = 'attribute vec2 p;void main(){gl_Position=vec4(p,0.,1.);}';
const CEU = `precision highp float;uniform vec2 meio;uniform float k,forca;uniform vec3 f,d,t;uniform mat3 g;uniform sampler2D foto;
void main(){vec2 q=(gl_FragCoord.xy-meio)/(2.*k);float s=dot(q,q);vec3 v=g*((d*2.*q.x+t*2.*q.y+f*(1.-s))/(1.+s));
vec2 u=vec2(.5-atan(v.y,v.x)/6.2831853,.5-asin(clamp(v.z,-1.,1.))/3.14159265);vec3 c=texture2D(foto,u).rgb;
float l=length((gl_FragCoord.xy-meio)/meio);gl_FragColor=vec4(pow(min(c*1.5,1.),vec3(.86))*forca*(1.-.28*smoothstep(.5,1.45,l)),1.);}`;
const GALAXIA = [-0.0016662, 0.4797761, -0.8773894, -0.8904951, -0.3999162, -0.2169921, -0.4549898, 0.7809494, 0.4279046];

export function programa(gl, vertice, fragmento) {
  const p = gl.createProgram();
  for (const [tipo, texto] of [[gl.VERTEX_SHADER, vertice], [gl.FRAGMENT_SHADER, fragmento]]) {
    const s = gl.createShader(tipo);
    gl.shaderSource(s, texto); gl.compileShader(s);
    if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s));
    gl.attachShader(p, s);
  }
  gl.linkProgram(p); gl.useProgram(p);
  return p;
}
export function criarCeu(tela) {
  const gl = tela.getContext('webgl', { antialias: false, alpha: false });
  if (!gl) return { pronto: Promise.resolve(false), pintar() {} };
  const p = programa(gl, VERTICE, CEU), u = (n) => gl.getUniformLocation(p, n);
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
  gl.enableVertexAttribArray(0); gl.bindAttribLocation(p, 0, 'p'); gl.linkProgram(p); gl.useProgram(p); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
  const lugar = Object.fromEntries(['meio', 'k', 'forca', 'f', 'd', 't', 'g'].map((n) => [n, u(n)]));
  gl.uniformMatrix3fv(lugar.g, false, GALAXIA);
  let cheia = false;
  const pronto = new Promise((feito) => {
    const foto = new Image();
    foto.onload = () => {
      gl.bindTexture(gl.TEXTURE_2D, gl.createTexture());
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, foto);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.REPEAT); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
      cheia = true; feito(true);
    };
    foto.onerror = () => feito(false);
    foto.src = new URL(gl.getParameter(gl.MAX_TEXTURE_SIZE) >= 4096 && innerWidth > 700 ? 'fotos/via.webp' : 'fotos/via-menor.webp', import.meta.url).href;
  });
  return {
    pronto,
    pintar({ frente, direita, topo, escala, centro, forca = 1 }) {
      const e = Math.min(devicePixelRatio || 1, 2), l = Math.round(tela.clientWidth * e), a = Math.round(tela.clientHeight * e);
      if (!cheia || !l) return;
      if (tela.width !== l || tela.height !== a) { tela.width = l; tela.height = a; gl.viewport(0, 0, l, a); }
      gl.uniform2f(lugar.meio, centro === undefined ? l / 2 : centro * e, a / 2); gl.uniform1f(lugar.k, escala * e); gl.uniform1f(lugar.forca, forca);
      gl.uniform3fv(lugar.f, frente); gl.uniform3fv(lugar.d, direita); gl.uniform3fv(lugar.t, topo);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
    },
  };
}
