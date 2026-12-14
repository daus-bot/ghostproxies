#!/usr/bin/env python3
"""
Point a zone's apex (+ www) at GitHub Pages for this site.

Requires a Cloudflare token with Zone -> DNS -> Edit on the target zone.
A Worker-domain route is NOT needed: GitHub Pages terminates TLS itself, so
the records must be DNS-only (grey cloud) or Let's Encrypt cannot validate.

Usage:
    python3 worker/dns_setup.py <TOKEN> mynodes.dev
    python3 worker/dns_setup.py <TOKEN> mynodes.dev --dry-run
"""
import json
import sys
import urllib.error
import urllib.request

API = "https://api.cloudflare.com/client/v4"
GH_IPS = ["185.199.108.153", "185.199.109.153", "185.199.110.153", "185.199.111.153"]
GH_HOST = "daus-bot.github.io"


def call(tok, method, path, body=None):
    req = urllib.request.Request(
        API + path, data=body, method=method,
        headers={"Authorization": f"Bearer {tok}", "Content-Type": "application/json"},
    )
    try:
        r = urllib.request.urlopen(req, timeout=30)
        raw = r.read()
        return json.loads(raw) if raw.strip() else {"success": True, "result": {}}
    except urllib.error.HTTPError as e:
        raw = e.read()
        try:
            return json.loads(raw)
        except Exception:
            return {"success": False, "errors": [{"message": f"HTTP {e.code}"}]}


def err(r):
    e = (r.get("errors") or [{}])[0]
    return f"{e.get('code')} {str(e.get('message'))[:80]}"


def ensure(tok, zid, name, rtype, content, dry):
    """Create or update one record; never deletes anything else."""
    got = call(tok, "GET", f"/zones/{zid}/dns_records?name={name}&type={rtype}")
    body = json.dumps({
        "type": rtype, "name": name, "content": content,
        "ttl": 1, "proxied": False,
    }).encode()
    if got.get("success") and got.get("result"):
        rid = got["result"][0]["id"]
        cur = got["result"][0]
        if cur["content"] == content and not cur.get("proxied"):
            print(f"    ok    {rtype:5s} {name:24s} -> {content} (sudah benar)")
            return
        if dry:
            print(f"    set   {rtype:5s} {name:24s} -> {content} (dari {cur['content']}, proxied={cur.get('proxied')})")
            return
        r = call(tok, "PUT", f"/zones/{zid}/dns_records/{rid}", body)
    else:
        if dry:
            print(f"    add   {rtype:5s} {name:24s} -> {content}")
            return
        r = call(tok, "POST", f"/zones/{zid}/dns_records", body)
    print(f"    {'ok   ' if r.get('success') else 'FAIL '} {rtype:5s} {name:24s} -> {content}"
          + ("" if r.get("success") else f"   [{err(r)}]"))


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) < 2:
        sys.exit(__doc__)
    tok, zone = args[0], args[1]
    dry = "--dry-run" in sys.argv

    z = call(tok, "GET", f"/zones?name={zone}")
    if not (z.get("success") and z.get("result")):
        sys.exit(f"  zone {zone!r} tidak terlihat token ini: {err(z)}")
    zid = z["result"][0]["id"]
    print(f"  zone: {zone} ({zid}){'  [DRY RUN]' if dry else ''}")

    for ip in GH_IPS:
        ensure(tok, zid, zone, "A", ip, dry)
    ensure(tok, zid, f"www.{zone}", "CNAME", GH_HOST, dry)

    print(f"\n  Selesai. GitHub Pages akan menerbitkan sertifikat untuk {zone}"
          "\n  dalam 1-5 menit (pastikan cname repo = " + zone + ").")


if __name__ == "__main__":
    main()
