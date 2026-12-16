/* Cache para uso sem rede. Gerado por hooks/wiki.py a cada build: não edite site/sw.js.
   Páginas: rede primeiro (sempre a versão mais nova); sem rede, a última cópia guardada.
   Demais arquivos: a cópia guardada na hora, atualizada em segundo plano. */
const VERSAO = '__VERSAO__';
const PRECARGA = __PRECARGA__;
const CACHE_PAGINAS = 'paginas-' + VERSAO;
const CACHE_ARQUIVOS = 'arquivos';
const ESPERA_REDE = 4000;   // ms; rede lenta do hospital → cai para a cópia guardada

self.addEventListener('install', (e) => {
  e.waitUntil(
    caches.open(CACHE_PAGINAS)
      .then((c) => Promise.allSettled(PRECARGA.map((u) => c.add(new Request(u, { cache: 'reload' })))))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', (e) => {
  e.waitUntil(
    caches.keys()
      .then((nomes) => Promise.all(nomes
        .filter((n) => n.startsWith('paginas-') && n !== CACHE_PAGINAS)
        .map((n) => caches.delete(n))))
      .then(() => self.clients.claim())
  );
});

function comPrazo(promessa, ms) {
  return new Promise((ok, falha) => {
    const t = setTimeout(() => falha(new Error('tempo')), ms);
    promessa.then((r) => { clearTimeout(t); ok(r); }, (err) => { clearTimeout(t); falha(err); });
  });
}

async function pagina(req) {
  const cache = await caches.open(CACHE_PAGINAS);
  const rede = fetch(req).then((r) => {
    if (r.ok) cache.put(req, r.clone());
    return r;
  });
  try {
    return await comPrazo(rede, ESPERA_REDE);
  } catch (_) {
    const guardada = await cache.match(req, { ignoreSearch: true });
    if (guardada) return guardada;
    try { return await rede; } catch (_) { /* sem rede e sem cópia */ }
    return new Response(
      '<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width">' +
      '<title>Sem conexão</title><body style="font-family:sans-serif;padding:2rem;max-width:36rem">' +
      '<h1>Sem conexão</h1><p>Esta página ainda não tinha sido aberta neste aparelho, por isso não há cópia ' +
      'guardada. Os protocolos e as calculadoras ficam disponíveis sem rede depois da primeira visita ao site.</p>' +
      '<p><a href="' + self.registration.scope + '">Voltar ao início</a></p>',
      { status: 503, headers: { 'Content-Type': 'text/html; charset=utf-8' } });
  }
}

async function arquivo(req) {
  const cache = await caches.open(CACHE_ARQUIVOS);
  const guardado = await caches.match(req);
  const rede = fetch(req).then((r) => {
    if (r.ok) cache.put(req, r.clone());
    return r;
  }).catch(() => guardado);
  return guardado || rede;
}

self.addEventListener('fetch', (e) => {
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (url.origin !== location.origin || !url.pathname.startsWith(new URL(self.registration.scope).pathname)) return;
  if (req.mode === 'navigate') e.respondWith(pagina(req));
  else e.respondWith(arquivo(req));
});
