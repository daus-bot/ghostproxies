#!/usr/bin/env python3
"""
Bind a custom hostname to the deployed edge-mirror Worker.

Requires a Cloudflare token with BOTH:
    Zone    -> DNS            -> Edit   (zone: mynodes.dev)
    Account -> Workers Routes -> Edit

The token in ~/.cf.env cannot do this ("Method not allowed for this
authentication scheme"), so pass a stronger token as argv[1].

Usage:
    python3 worker/bind_domain.py <TOKEN> gp.mynodes.dev [service]
"""
import json
import re
import sys
import urllib.error
import urllib.request

API = "https://api.cloudflare.com/client/v4"


def call(tok, method, path, body=None):
    req = urllib.request.Request(
        API + path, data=body, method=method,
        headers={"Authorization": f"Bearer {tok}", "Content-Type": "application/json"},
    )
    try:
        return json.load(urllib.request.urlopen(req, timeout=60))
    except urllib.error.HTTPError as e:
        try:
            return json.loads(e.read().decode())
        except Exception:
            return {"success": False, "errors": [{"message": f"HTTP {e.code}"}]}


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    tok, hostname = sys.argv[1], sys.argv[2]
    service = sys.argv[3] if len(sys.argv) > 3 else "ghostproxies-pages"
    zone = hostname.split(".", 1)[1]

    z = call(tok, "GET", f"/zones?name={zone}")
    if not (z.get("success") and z.get("result")):
        sys.exit(f"  zone {zone!r} not visible to this token: {z.get('errors')}")
    zid = z["result"][0]["id"]
    acct = z["result"][0]["account"]["id"]
    print(f"  zone   : {zone} ({zid})")
    print(f"  account: {acct}")

    d = call(tok, "GET", f"/accounts/{acct}/workers/domains")
    for x in d.get("result") or []:
        if x.get("hostname") == hostname:
            print(f"  already bound to service {x.get('service')}")
            if x.get("service") != service:
                sys.exit("  refusing to steal an existing hostname binding")
            return

    body = json.dumps({
        "zone_id": zid, "hostname": hostname,
        "service": service, "environment": "production",
    }).encode()
    r = call(tok, "POST", f"/accounts/{acct}/workers/domains", body)
    if r.get("success"):
        res = r["result"]
        print(f"\n  LIVE: https://{res['hostname']}  -> {res['service']}")
        print("  (Cloudflare issues the certificate on its own; takes ~1-2 min)")
    else:
        err = (r.get("errors") or [{}])[0]
        sys.exit(f"  bind FAILED: {err.get('code')} {err.get('message')}")


if __name__ == "__main__":
    main()
