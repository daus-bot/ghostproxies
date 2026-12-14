// src/index.js
// REVISI: proxy.mynodes.dev melayani GhostProxies Proxy Builder di "/".
//
// Kontrak bypass (?url=...) TIDAK BERUBAH SAMA SEKALI.
// Situs HANYA dilayani untuk hostname yang ada di SITE_HOSTS — hostname lain yang
// memakai script ini (dl1-4.mynodes.dev, speed.cloudflare.com.proxy.mynodes.dev)
// tetap berperilaku persis seperti versi asli (400 tanpa ?url=).
//
// Rollback: deploy ulang /tmp/gp-backup/bypass-proxy-index.js

const SITE_HOSTS = new Set([
  "proxy.mynodes.dev",
]);

const SITE_ORIGIN = "https://mynodes.dev";
const RAW_ORIGIN = "https://raw.githubusercontent.com/daus-bot/ghostproxies/main/public";

const FALLBACK_MSG = "BYPASS PROXY - Usage: ?url=https://example.com/file";

const MIME = {
  html: "text/html; charset=utf-8",
  json: "application/json; charset=utf-8",
  css: "text/css; charset=utf-8",
  js: "application/javascript; charset=utf-8",
  svg: "image/svg+xml",
  png: "image/png",
  ico: "image/x-icon",
  txt: "text/plain; charset=utf-8",
  webmanifest: "application/manifest+json",
};

function mimeFor(path) {
  // raw.githubusercontent.com serves .html as text/plain -> never trust its header
  const ext = (path.split(".").pop() || "").toLowerCase();
  return MIME[ext] || "application/octet-stream";
}

// Copy upstream response, dropping headers that break a re-served body.
function cleanHeaders(res) {
  const h = new Headers(res.headers);
  for (const k of ["content-encoding", "content-length", "transfer-encoding", "connection"]) {
    h.delete(k);
  }
  return h;
}

async function serveSite(request) {
  const url = new URL(request.url);
  let path = url.pathname;
  if (path === "/" || path === "") path = "/index.html";

  // 1) Primary: the live Pages origin — correct Content-Type, already certified.
  try {
    const r = await fetch(SITE_ORIGIN + path, {
      headers: { "User-Agent": "bypass-proxy/site" },
      redirect: "follow",
      cf: { cacheTtl: 300, cacheEverything: true },
    });
    if (r.status === 200) {
      const h = cleanHeaders(r);
      h.set("Access-Control-Allow-Origin", "*");
      h.set("X-Served-By", "ghostproxies-site");
      return new Response(r.body, { status: 200, headers: h });
    }
  } catch (e) {}

  // 2) Fallback: raw file straight from the repo, Content-Type set by hand.
  try {
    const r = await fetch(RAW_ORIGIN + path, {
      headers: { "User-Agent": "bypass-proxy/site" },
      redirect: "follow",
      cf: { cacheTtl: 300, cacheEverything: true },
    });
    if (r.status === 200) {
      const h = cleanHeaders(r);
      h.set("Content-Type", mimeFor(path));
      h.set("Access-Control-Allow-Origin", "*");
      h.set("X-Served-By", "ghostproxies-site-raw");
      return new Response(r.body, { status: 200, headers: h });
    }
  } catch (e) {}

  return null;
}

var index_default = {
  async fetch(request, env, ctx) {
    const url = new URL(request.url);
    const targetUrl = url.searchParams.get("url");

    // ---- original bypass path, unchanged ----
    if (targetUrl) {
      try {
        const target = new URL(targetUrl);
        const reqHeaders = new Headers(request.headers);
        reqHeaders.set("User-Agent", "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36");
        reqHeaders.set("Accept", "*/*");
        const range = request.headers.get("Range");
        if (range) reqHeaders.set("Range", range);
        const response = await fetch(target.toString(), {
          method: request.method,
          headers: reqHeaders,
          redirect: "follow"
        });
        const newHeaders = new Headers(response.headers);
        newHeaders.set("Access-Control-Allow-Origin", "*");
        newHeaders.set("Access-Control-Expose-Headers", "Content-Range, Accept-Ranges, Content-Length");
        newHeaders.set("Accept-Ranges", "bytes");
        return new Response(response.body, {
          status: response.status,
          statusText: response.statusText,
          headers: newHeaders
        });
      } catch (e) {
        return new Response("Proxy Error: " + e.message, { status: 500 });
      }
    }

    // ---- no ?url= ----
    // Site is served ONLY on SITE_HOSTS. Every other hostname keeps the original 400,
    // so dl1-4.mynodes.dev and speed.cloudflare.com.proxy.mynodes.dev are untouched.
    if (SITE_HOSTS.has(url.hostname)) {
      try {
        const site = await serveSite(request);
        if (site) return site;
      } catch (e) {}
    }

    return new Response(FALLBACK_MSG, { status: 400 });
  }
};
export {
  index_default as default
};
