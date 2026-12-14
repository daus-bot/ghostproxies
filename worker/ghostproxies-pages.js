// Ghost Proxies — static builder, served edge-side via Cloudflare Worker.
// Source of truth stays in the GitHub repo (public/). The Worker just mirrors it
// and fixes Content-Type, since raw.githubusercontent serves .html as text/plain.

const ORIGIN = 'https://raw.githubusercontent.com/daus-bot/ghostproxies/main/public';

const TYPES = {
  html: 'text/html; charset=utf-8',
  json: 'application/json; charset=utf-8',
  css:  'text/css; charset=utf-8',
  js:   'application/javascript; charset=utf-8',
  mjs:  'application/javascript; charset=utf-8',
  svg:  'image/svg+xml',
  png:  'image/png',
  jpg:  'image/jpeg',
  jpeg: 'image/jpeg',
  webp: 'image/webp',
  ico:  'image/x-icon',
  txt:  'text/plain; charset=utf-8',
  xml:  'application/xml; charset=utf-8',
  webmanifest: 'application/manifest+json',
};

function guessType(path) {
  const clean = path.split('?')[0].split('#')[0];
  if (clean.endsWith('/')) return TYPES.html;
  const ext = clean.includes('.') ? clean.split('.').pop().toLowerCase() : 'html';
  return TYPES[ext] || 'application/octet-stream';
}

addEventListener('fetch', (event) => {
  event.respondWith(handle(event.request));
});

async function handle(request) {
  if (request.method !== 'GET' && request.method !== 'HEAD') {
    return new Response('method not allowed', { status: 405, headers: { allow: 'GET, HEAD' } });
  }

  const url = new URL(request.url);
  let path = decodeURIComponent(url.pathname);
  if (path === '' || path === '/') path = '/index.html';
  if (path.includes('..')) return new Response('bad request', { status: 400 });

  let upstream;
  try {
    upstream = await fetch(ORIGIN + path, {
      cf: { cacheTtl: 300, cacheEverything: true },
      headers: { 'user-agent': 'ghostproxies-pages-worker' },
    });
  } catch (err) {
    return new Response('upstream error: ' + err.message, { status: 502 });
  }

  if (!upstream.ok) {
    return new Response('not found: ' + path, {
      status: upstream.status === 404 ? 404 : 502,
      headers: { 'content-type': 'text/plain; charset=utf-8' },
    });
  }

  const headers = new Headers({
    'content-type': guessType(path),
    'cache-control': 'public, max-age=300, s-maxage=300',
    'x-served-by': 'cf-worker/ghostproxies-pages',
    'x-content-source': 'github:daus-bot/ghostproxies',
    'access-control-allow-origin': '*',
  });
  const len = upstream.headers.get('content-length');
  if (len) headers.set('content-length', len);

  if (request.method === 'HEAD') return new Response(null, { status: 200, headers });
  return new Response(upstream.body, { status: 200, headers });
}
