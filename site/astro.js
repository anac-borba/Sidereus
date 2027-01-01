const VERTICE = 'attribute vec2 p;void main(){gl_Position=vec4(p,0.,1.);}';
const PINTURA = `precision highp float;uniform vec2 u,c;uniform float r,t,k,n,u_n;uniform vec3 a,b,e;
float h(vec3 p){p=fract(p*.3183+.1);p*=17.;return fract(p.x*p.y*p.z*(p.x+p.y+p.z));}
float z(vec3 x){vec3 i=floor(x),f=fract(x);f=f*f*(3.-2.*f);return mix(mix(mix(h(i),h(i+vec3(1,0,0)),f.x),mix(h(i+vec3(0,1,0)),h(i+vec3(1,1,0)),f.x),f.y),mix(mix(h(i+vec3(0,0,1)),h(i+vec3(1,0,1)),f.x),mix(h(i+vec3(0,1,1)),h(i+vec3(1,1,1)),f.x),f.y),f.z);}
float w(vec3 p){float s=0.,m=.5;for(int i=0;i<5;i++){s+=m*z(p);p=p*2.03+7.;m*=.5;}return s;}
void main(){vec2 q=(gl_FragCoord.xy-c)/r;float l=length(q);vec4 o=vec4(0.);
 if(n>.5){vec2 g=floor(gl_FragCoord.xy/u.y*70.);float s=h(vec3(g,3.));vec2 f=fract(gl_FragCoord.xy/u.y*70.)-.5;f-=(vec2(h(vec3(g,5.)),h(vec3(g,9.)))-.5)*.7;if(s>.965)o=vec4(vec3(1.),1.)*smoothstep(.13,.0,length(f))*(s-.965)*26.;}
 if(k<.5){float gl=exp(-max(l-1.,0.)*3.2)*.55;o=max(o,vec4(mix(a,b,.6)*gl,gl*(n>.5?1.:.7)));}
 else{float gl=exp(-max(l-1.,0.)*16.)*.35;if(n>.5)o=max(o,vec4(b*gl,gl));}
 if(l<1.){vec3 v=vec3(q,sqrt(1.-l*l));float in_=.38;v.xy=mat2(cos(in_),sin(in_),-sin(in_),cos(in_))*v.xy;float g=t*.16;vec3 s=vec3(v.x*cos(g)+v.z*sin(g),v.y,-v.x*sin(g)+v.z*cos(g));vec3 x;float ld;
  if(k<.5){float f=w(s*7.+t*.05),m=w(s*2.2-t*.02);x=mix(a,b,smoothstep(.2,.62,f));x=mix(x,e,smoothstep(.5,.85,f*.7+m*.5));x*=1.-.55*smoothstep(.66,.74,w(s*3.+11.));ld=.45+.55*sqrt(1.-l*l);x*=mix(vec3(1.,.72,.5),vec3(1.),ld)*(.55+.55*ld);}
  else if(k>1.5){vec3 y=s*2.3+w(s*3.)*.5;float f=w(y),m=w(s*9.);x=mix(a,b,smoothstep(.3,.7,f*.75+m*.25));x=mix(x,e,u_n*smoothstep(.5,.72,w(s*vec3(2.,3.4,2.)+t*.012+4.)));
   float lz=dot(normalize(vec3(q,sqrt(1.-l*l))),normalize(vec3(-.5,.45,.75)));x*=.1+1.05*smoothstep(-.12,.95,lz)*(.82+.36*m);x+=e*.3*u_n*pow(1.-sqrt(1.-l*l),3.)*smoothstep(-.1,.6,lz);}
  else{float y=s.y*5.+w(s*vec3(1.6,5.,1.6))*1.7+.25*w(s*6.+t*.03);float f=.5+.5*sin(y*2.1),m=w(vec3(s.x*2.5,s.y*13.,s.z*2.5)+w(s*3.)*1.4);x=mix(a,b,smoothstep(.1,.9,f*.55+m*.6));x=mix(x,e,smoothstep(.62,1.,m*.8+f*.35));vec2 oc=vec2(atan(s.x,s.z)-.6,(s.y+.28)*2.6);x=mix(x,e,.75*smoothstep(.34,.1,length(oc)));
   float lz=dot(normalize(vec3(q,sqrt(1.-l*l))),normalize(vec3(-.5,.45,.75)));x*=.16+1.02*smoothstep(-.25,.95,lz);x+=b*.35*pow(1.-sqrt(1.-l*l),3.)*smoothstep(-.1,.6,lz);}
  float m=smoothstep(1.,1.-2.2/r,l);o=mix(o,vec4(x,1.),m);}
 gl_FragColor=vec4(min(o.rgb,vec3(1.)),o.a);}`;
const rgb = (s) => [1, 3, 5].map((i) => parseInt(s.slice(i, i + 2), 16) / 255);

export function criarAstro(tela) {
  const gl = tela.getContext('webgl', { antialias: true, alpha: true, premultipliedAlpha: true });
  if (!gl) return { mostrar() {}, parar() {} };
  const programa = gl.createProgram();
  for (const [tipo, texto] of [[gl.VERTEX_SHADER, VERTICE], [gl.FRAGMENT_SHADER, PINTURA]]) {
    const s = gl.createShader(tipo);
    gl.shaderSource(s, texto); gl.compileShader(s);
    if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s));
    gl.attachShader(programa, s);
  }
  gl.linkProgram(programa); gl.useProgram(programa);
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
  const p = gl.getAttribLocation(programa, 'p');
  gl.enableVertexAttribArray(p); gl.vertexAttribPointer(p, 2, gl.FLOAT, false, 0, 0);
  const u = Object.fromEntries(['u', 'c', 'r', 't', 'k', 'n', 'u_n', 'a', 'b', 'e'].map((n) => [n, gl.getUniformLocation(programa, n)]));
  const calmo = matchMedia('(prefers-reduced-motion: reduce)');
  let astro = null, lugar = null, pedido = 0;
  function quadro(ms) {
    const e = Math.min(devicePixelRatio || 1, 1.5), l = tela.clientWidth, a = tela.clientHeight;
    pedido = requestAnimationFrame(quadro);
    if (!l || !astro) return;
    if (tela.width !== Math.round(l * e) || tela.height !== Math.round(a * e)) { tela.width = Math.round(l * e); tela.height = Math.round(a * e); gl.viewport(0, 0, tela.width, tela.height); lugar = null; }
    const alvo = l <= 800 ? [l / 2, innerHeight * 0.27, Math.min(l * 0.36, innerHeight * 0.2)] : [l * (astro.esquerda ? 0.27 : 0.73), Math.min(a, innerHeight) * 0.5, Math.min(innerHeight * 0.34, l * 0.2)];
    lugar = !lugar || calmo.matches ? alvo : lugar.map((v, i) => v + (alvo[i] - v) * 0.09);
    gl.uniform2f(u.u, tela.width, tela.height); gl.uniform2f(u.c, lugar[0] * e, tela.height - lugar[1] * e); gl.uniform1f(u.r, lugar[2] * e);
    gl.uniform1f(u.t, calmo.matches ? 4 : ms / 1000); gl.uniform1f(u.k, astro.tipo); gl.uniform1f(u.n, 1); gl.uniform1f(u.u_n, astro.nuvens ?? 0);
    gl.uniform3fv(u.a, rgb(astro.cores[0])); gl.uniform3fv(u.b, rgb(astro.cores[1])); gl.uniform3fv(u.e, rgb(astro.cores[2]));
    gl.drawArrays(gl.TRIANGLES, 0, 3);
  }
  return {
    mostrar(novo) { astro = novo; cancelAnimationFrame(pedido); pedido = requestAnimationFrame(quadro); },
    parar() { cancelAnimationFrame(pedido); lugar = null; },
  };
}
