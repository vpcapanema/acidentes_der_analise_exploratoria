/* Insere a barra de navegação entre as páginas logo abaixo do cabeçalho (hero) de cada página. */
(() => {
  const PAGINAS = [
    ['./', 'Início', ['', 'index']],
    ['painel', 'Painel Integrado', ['painel']],
    ['dashboard_principal', 'Dashboard Interativo', ['dashboard_principal']],
    ['dashboard', 'Dashboard Compacto', ['dashboard']],
    ['RELATORIO_EXECUTIVO', 'Relatório Executivo', ['relatorio_executivo']],
    ['GUIA_ACESSO', 'Guia de Acesso', ['guia_acesso']],
    ['glossario', 'Glossário', ['glossario']],
  ];
  function montar() {
    const ancora = document.querySelector('.page-hero') || document.querySelector('.gl-heading');
    if (!ancora || document.querySelector('.pli-subnav')) return;
    const atual = location.pathname.split('/').pop().replace(/\.html$/, '').toLowerCase();
    const nav = document.createElement('nav');
    nav.className = 'pli-subnav';
    nav.setAttribute('aria-label', 'Páginas do Acidentes DER');
    nav.innerHTML = '<ul>' + PAGINAS.map(([href, rot, ids]) =>
      `<li><a href="${href}"${ids.includes(atual) ? ' aria-current="page"' : ''}>${rot}</a></li>`).join('') + '</ul>';
    ancora.insertAdjacentElement('afterend', nav);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', montar); else montar();
})();
