const calmo = matchMedia('(prefers-reduced-motion:reduce)').matches;
const olho = new IntersectionObserver((lista) => lista.forEach((e) => { if (e.isIntersecting) { e.target.classList.add('v'); olho.unobserve(e.target); } }), { rootMargin: '0px 0px -8% 0px' });
if (!calmo) {
  const fotos = [...document.querySelectorAll('.faixa-foto > img')];
  const mover = () => fotos.forEach((i) => { const r = i.parentElement.getBoundingClientRect(); if (r.bottom > 0 && r.top < innerHeight) { const k = (r.top + r.height / 2 - innerHeight / 2) / innerHeight; i.style.transform = `translateY(${k * -9}%) scale(1.2)`; } });
  addEventListener('scroll', () => requestAnimationFrame(mover), { passive: true }); mover();
  for (const t of document.querySelectorAll('.capa h1:not(#nome), .fala h1, .titulo')) {
    t.innerHTML = t.textContent.split(' ').map((p, i) => `<span class="s" style="--i:${i}">${p}</span>`).join(' ').replace(/(passa\.|passes\.)<\/span> /, '$1</span><br>');
    olho.observe(t);
  }
  const blocos = '.capa .lide, #nome, .fala .lide, .janela .lide, .miolo > .lide, .lado-a-lado > img, .lado-a-lado .lide, .numeros > *, .mundos figure, .conteudo > :not(section, .fora, .faixa-foto), .faixa-foto .lide, .conteudo > section, .duplo > *, .fim > *';
  for (const b of document.querySelectorAll(blocos)) {
    const ordem = b.matches('.numeros > *, .mundos figure, .fim > *') ? [...b.parentElement.children].indexOf(b) * 2 : b.matches('.capa .lide, .fala .lide') ? 5 : 0;
    b.classList.add('s'); b.style.setProperty('--i', ordem);
    olho.observe(b);
  }
}
