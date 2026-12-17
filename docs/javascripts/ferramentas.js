/* Página Ferramentas: busca por nome ou assunto; esconde as ferramentas e os temas que não combinam. */
(function () {
  'use strict';
  function sem(t) { return t.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, ''); }
  function iniciar() {
    const campo = document.getElementById('ferr-busca');
    if (!campo || campo.dataset.pronto) return;
    campo.dataset.pronto = '1';
    const itens = [...document.querySelectorAll('.ferr-topico li')];
    const topicos = [...document.querySelectorAll('.ferr-topico')];
    const contagem = document.querySelector('.ferr-contagem');
    const vazio = document.querySelector('.ferr-vazio');
    campo.addEventListener('input', () => {
      const q = sem(campo.value.trim());
      let achou = 0;
      itens.forEach((li) => {
        const ok = !q || sem(li.dataset.busca).includes(q);
        li.hidden = !ok;
        if (ok) achou++;
      });
      topicos.forEach((d) => {
        const visiveis = d.querySelectorAll('li:not([hidden])').length;
        d.hidden = q ? visiveis === 0 : false;          /* sem busca, todos os temas aparecem */
        if (q && visiveis) d.open = true;
      });
      contagem.textContent = `${achou} ${achou === 1 ? 'ferramenta' : 'ferramentas'}`;
      vazio.hidden = achou !== 0;
    });
    /* abre o tema ao clicar nele no índice da direita */
    window.addEventListener('hashchange', abrirDoHash);
    abrirDoHash();
  }
  function abrirDoHash() {
    const d = location.hash && document.getElementById(decodeURIComponent(location.hash.slice(1)));
    if (d && d.classList.contains('ferr-topico')) d.open = true;
  }
  if (typeof document$ !== 'undefined') document$.subscribe(iniciar);
  else document.addEventListener('DOMContentLoaded', iniciar);
})();
