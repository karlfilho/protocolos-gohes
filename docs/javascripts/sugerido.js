/* Artigo sugerido da página inicial: sorteia um artigo da Wiki a cada visita (nada é registrado). */
(function () {
  'use strict';
  /* Em telas largas o quadro vai para a coluna da direita; nas estreitas, volta ao lugar no texto. */
  function lateral(caixa) {
    const marca = document.createComment('artigo-sugerido');
    caixa.before(marca);
    const larga = window.matchMedia('(min-width: 76.25em)');
    function posicionar() {
      const coluna = document.querySelector('.md-sidebar--secondary .md-sidebar__inner');
      if (larga.matches && coluna) coluna.appendChild(caixa); else marca.after(caixa);
    }
    posicionar();
    larga.addEventListener('change', posicionar);
  }

  function iniciar() {
    const caixa = document.querySelector('.artigo-sugerido');
    if (!caixa || caixa.dataset.pronto) return;
    caixa.dataset.pronto = '1';
    let lista;
    try { lista = JSON.parse(caixa.querySelector('.sugerido-dados').textContent); } catch (e) { return; }
    if (!lista.length) return;
    const titulo = caixa.querySelector('.sugerido-titulo a');
    const ler = caixa.querySelector('.sugerido-ler');
    const resumo = caixa.querySelector('.sugerido-resumo');
    const outro = caixa.querySelector('.sugerido-outro');
    let atual = -1;
    function sortear() {
      let i = Math.floor(Math.random() * lista.length);
      if (lista.length > 1 && i === atual) i = (i + 1) % lista.length;   // nunca repete o anterior
      atual = i;
      titulo.textContent = lista[i].t;
      titulo.href = ler.href = lista[i].u;
      resumo.textContent = lista[i].r;
    }
    sortear();
    if (caixa.classList.contains('sugerido-lateral')) lateral(caixa);
    if (lista.length > 1) { outro.hidden = false; outro.addEventListener('click', sortear); }
  }
  if (typeof document$ !== 'undefined') document$.subscribe(iniciar);
  else document.addEventListener('DOMContentLoaded', iniciar);
})();
