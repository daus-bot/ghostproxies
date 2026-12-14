# Deploy notes — Ghost Proxies static builder

## Status

| Target | State |
|---|---|
| GitHub Pages (`build_type=workflow`) | deployed, artifact OK, custom domain set |
| `proxy.mynodes.dev` | **BLOCKED** — hostname already bound to the user's `bypass-proxy` Worker |
| Cloudflare Worker edge mirror | **LIVE** |

## Live URL (works now)

```
https://ghostproxies-pages.izatullaili42.workers.dev
```

Serves the same content as GitHub Pages, edge-cached, correct Content-Type.
Source of truth = `public/` in this repo (`raw.githubusercontent.com`).

## Why `proxy.mynodes.dev` cannot be used

```
GET /accounts/<acct>/workers/domains
  hostname: proxy.mynodes.dev
  service : bypass-proxy          <-- the user's internet-bypass Worker
```

A Worker custom domain takes precedence over plain DNS, so no CNAME will win.
Rebinding it would break the bypass that client devices point at.

## What is needed to get a `*.mynodes.dev` hostname

The available Cloudflare token (`~/.cf.env`) has:

```
zones:read          OK   (all 5 zones)
workers:write       OK   (scripts deploy fine)
workers:routes      NO   "No access to the specified resource"
workers:domains     NO   "Method not allowed for this authentication scheme"
dns_records         NO   "Authentication error"
pages:projects      NO   "Authentication error"
```

Unblock (either one, ~30s in the dashboard):

1. **Create token** — My Profile → API Tokens → Create Token → Custom token:
   `Permissions: Zone → DNS → Edit` + `Zone → Workers Routes → Edit`,
   `Zone Resources: Include → mynodes.dev`. Then:

   ```bash
   python3 worker/bind_domain.py <NEW_TOKEN> gp.mynodes.dev
   ```

2. **Whitelist this IP** on the existing DNS-capable token
   (`Client IP Address Filtering` → add `103.142.255.239`).

## Redeploy the Worker

```bash
python3 worker/deploy.py
```

Reads `CF_API_TOKEN` / `CF_ACCOUNT_ID` from `~/.cf.env`, uploads
`worker/ghostproxies-pages.js`, and enables the `workers.dev` subdomain.

## Fallback (no Cloudflare involvement)

Remove the custom domain from the GitHub Pages settings and the site is
reachable at `https://daus-bot.github.io/ghostproxies/`.
