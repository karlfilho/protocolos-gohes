/* Registra o sw.js (cache para uso sem rede). Fora da prévia local, para não guardar rascunhos. */
(function () {
  'use strict';
  if (!('serviceWorker' in navigator)) return;
  if (/^(localhost|127\.|\[::1\])/.test(location.hostname)) return;
  window.addEventListener('load', function () {
    var base = (typeof __md_scope !== 'undefined') ? __md_scope : new URL('.', location);
    navigator.serviceWorker.register(new URL('sw.js', base)).catch(function () {});
  });
})();
