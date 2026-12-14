#!/usr/bin/env python3
"""
Deploy the edge mirror Worker for the Ghost Proxies static builder.

Reads CF_API_TOKEN / CF_ACCOUNT_ID from ~/.cf.env (or env), uploads
worker/ghostproxies-pages.js, and makes sure the workers.dev subdomain is on.

Usage:
    python3 worker/deploy.py [script-name]     # default: ghostproxies-pages
"""
import json
import os
import re
import sys
import urllib.error
import urllib.request

API = "https://api.cloudflare.com/client/v4"
HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_NAME = "ghostproxies-pages"


def creds():
    tok = os.environ.get("CF_API_TOKEN")
    acct = os.environ.get("CF_ACCOUNT_ID")
    if not (tok and acct):
        env = os.path.expanduser("~/.cf.env")
        if os.path.exists(env):
            raw = open(env).read()
            tok = tok or (re.findall(r'CF_API_TOKEN=["\']?([^\s"\']+)', raw) or [None])[0]
            acct = acct or (re.findall(r'CF_ACCOUNT_ID=["\']?([^\s"\']+)', raw) or [None])[0]
    if not (tok and acct):
        sys.exit("CF_API_TOKEN / CF_ACCOUNT_ID not found (env or ~/.cf.env)")
    return tok, acct


def call(tok, method, path, body=None, ctype="application/json"):
    req = urllib.request.Request(
        API + path, data=body, method=method,
        headers={"Authorization": f"Bearer {tok}", "Content-Type": ctype},
    )
    try:
        return json.load(urllib.request.urlopen(req, timeout=60))
    except urllib.error.HTTPError as e:
        try:
            return json.loads(e.read().decode())
        except Exception:
            return {"success": False, "errors": [{"message": f"HTTP {e.code}"}]}


def main():
    name = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_NAME
    tok, acct = creds()
    src = os.path.join(HERE, os.path.basename(__file__).replace("deploy.py", f"{name}.js"))
    if not os.path.exists(src):
        src = os.path.join(HERE, f"{DEFAULT_NAME}.js")
    js = open(src, "rb").read()
    print(f"  source : {src} ({len(js)} bytes)")
    print(f"  script : {name}")

    r = call(tok, "PUT", f"/accounts/{acct}/workers/scripts/{name}", js, "application/javascript")
    if not r.get("success"):
        err = (r.get("errors") or [{}])[0]
        sys.exit(f"  upload FAILED: {err.get('code')} {err.get('message')}")
    print("  upload : OK")

    r = call(tok, "POST", f"/accounts/{acct}/workers/scripts/{name}/subdomain",
             json.dumps({"enabled": True, "previews_enabled": False}).encode())
    print("  subdomain:", "OK" if r.get("success") else (r.get("errors") or [{}])[0].get("message"))

    sub = call(tok, "GET", f"/accounts/{acct}/workers/subdomain").get("result", {})
    host = sub.get("subdomain")
    if host:
        print(f"\n  LIVE: https://{name}.{host}.workers.dev")


if __name__ == "__main__":
    main()
