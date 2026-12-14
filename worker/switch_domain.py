#!/usr/bin/env python3
"""
Point the GitHub Pages site at a custom domain (and turn on Enforce HTTPS).

Usage:
    python3 worker/switch_domain.py mynodes.dev
    python3 worker/switch_domain.py mynodes.dev --no-https
    python3 worker/switch_domain.py --show

Reads the GitHub PAT from ~/.git-credentials (store-format, token as username).
Needs edit permission on the repo (fine-grained: Pages -> Read and write).
"""
import json
import os
import sys
import urllib.error
import urllib.request

REPO = "daus-bot/ghostproxies"
API = "https://api.github.com"


def token():
    raw = open(os.path.expanduser("~/.git-credentials")).read()
    for line in raw.splitlines():
        line = line.strip()
        if "@github.com" not in line:
            continue
        userinfo = line.replace("https://", "").split("@")[0]
        cand = userinfo.split(":", 1)[1] if ":" in userinfo else userinfo
        if cand.startswith(("ghp_", "github_pat_")):
            return cand
    sys.exit("no GitHub token found in ~/.git-credentials")


def call(method, path, body=None):
    req = urllib.request.Request(
        API + path,
        data=json.dumps(body).encode() if body else None,
        method=method,
        headers={
            "Authorization": f"Bearer {token()}",
            "Accept": "application/vnd.github+json",
            "Content-Type": "application/json",
        },
    )
    try:
        r = urllib.request.urlopen(req, timeout=30)
        raw = r.read()
        return json.loads(raw) if raw.strip() else {"_status": r.status}
    except urllib.error.HTTPError as e:
        raw = e.read()
        try:
            return json.loads(raw)
        except Exception:
            return {"_http": e.code, "_body": raw[:180].decode(errors="ignore")}


def show():
    p = call("GET", f"/repos/{REPO}/pages")
    cert = p.get("https_certificate") or {}
    print(f"  cname        : {p.get('cname')}")
    print(f"  build_type   : {p.get('build_type')}")
    print(f"  https_enforced: {p.get('https_enforced')}")
    print(f"  cert         : {cert.get('state')} {cert.get('domains')}")
    print(f"  url          : {p.get('html_url')}")


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args or args[0] == "--show":
        show()
        return
    domain = args[0]
    enforce = "--no-https" not in sys.argv

    print(f"  switching {REPO} -> {domain} (https_enforced={enforce})")
    r = call("PUT", f"/repos/{REPO}/pages",
             {"cname": domain, "build_type": "workflow", "https_enforced": enforce})
    if isinstance(r, dict) and r.get("_http") == 204:
        print("  update: OK")
    elif isinstance(r, dict) and (r.get("message") or r.get("_http")):
        sys.exit(f"  update FAILED: {r}")

    p = call("GET", f"/repos/{REPO}/pages")
    cert = p.get("https_certificate") or {}
    print(f"  cname={p.get('cname')} cert={cert.get('state')}")
    if cert.get("state") != "approved":
        print("\n  DNS not pointing here yet. Add at the registrar / Cloudflare:")
        print(f"    CNAME  {domain}  ->  daus-bot.github.io   (DNS only, grey cloud)")
        if domain.count(".") == 1:
            print("    apex: use 4x A records 185.199.108.153 .109.153 .110.153 .111.153")
        print("  GitHub issues the certificate automatically once DNS resolves.")


if __name__ == "__main__":
    main()
