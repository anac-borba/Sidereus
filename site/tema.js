(() => {
  const raiz = document.documentElement, escuro = matchMedia('(prefers-color-scheme: dark)'), ingles = raiz.lang === 'en';
  const guardado = () => { try { return localStorage.getItem('sidereus-tema'); } catch { return null; } };
  const aplicar = (tema) => {
    raiz.dataset.tema = tema;
    const b = document.getElementById('tema');
    if (b) b.ariaLabel = b.title = tema === 'noturno' ? (ingles ? 'Switch to light mode' : 'Mudar para o modo claro') : ingles ? 'Switch to night mode' : 'Mudar para o modo noturno';
    dispatchEvent(new Event('resize'));
  };
  const preferido = () => guardado() ?? (escuro.matches ? 'noturno' : 'claro');
  aplicar(preferido());
  escuro.addEventListener('change', () => aplicar(preferido()));
  addEventListener('storage', (e) => { if (e.key === 'sidereus-tema') aplicar(preferido()); });
  addEventListener('DOMContentLoaded', () => {
    if (document.body.classList.contains('operacoes')) return;
    const b = document.createElement('button');
    b.type = 'button'; b.id = 'tema';
    b.innerHTML = '<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><g class="ic-sol"><circle cx="12" cy="12" r="4.2"/><path d="M12 2.5v2.2M12 19.300v2.200M2.500 12h2.200M19.300 12h2.200M5.300 5.300l1.500 1.500M17.200 17.200l1.500 1.500M5.300 18.700l1.500-1.500M17.200 6.800l1.500-1.500"/></g><path class="ic-lua" stroke-linejoin="round" d="M20 14.200A8.300 8.300 0 0 1 9.800 4a8.300 8.300 0 1 0 10.200 10.200z"/></svg>';
    b.onclick = () => { const novo = raiz.dataset.tema === 'noturno' ? 'claro' : 'noturno'; try { localStorage.setItem('sidereus-tema', novo); } catch {} aplicar(novo); };
    document.querySelector('.topo nav').append(b);
    aplicar(raiz.dataset.tema);
  });
})();
