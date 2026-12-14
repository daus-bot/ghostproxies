#!/usr/bin/env python3
"""
Fetch katalog negara Ghost Proxies -> public/data.json

Dipakai oleh GitHub Actions (build-time). Endpoint katalog bersifat publik,
nggak butuh API key, jadi nggak ada secret yang kepakai di sini.

Jalan manual:  python3 scripts/fetch_catalog.py
"""
import json
import os
import sys
import time
import urllib.error
import urllib.request

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                   "public", "data.json")

CANDIDATES = [
    "https://ghostproxies.net/api/proxy/countries",
    "https://api.ghostproxies.net/api/proxy/countries",
    "https://docs.ghostproxies.net/api/proxy/countries",
]

UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")


def get(url, timeout=25):
    req = urllib.request.Request(url, headers={
        "User-Agent": UA,
        "Accept": "application/json, text/plain, */*",
    })
    with urllib.request.urlopen(req, timeout=timeout) as r:
        raw = r.read().decode("utf-8", "replace")
        return r.status, raw


def extract(payload):
    """Tarik daftar negara dari berbagai bentuk respons."""
    if isinstance(payload, list):
        return payload
    if not isinstance(payload, dict):
        return []
    for k in ("countries", "data", "results", "items"):
        v = payload.get(k)
        if isinstance(v, list):
            return v
        if isinstance(v, dict):
            for k2 in ("countries", "data", "results", "items"):
                if isinstance(v.get(k2), list):
                    return v[k2]
    return []


def main():
    countries, src, err = [], None, None

    for url in CANDIDATES:
        try:
            status, raw = get(url)
            if status != 200:
                err = f"{url} -> HTTP {status}"
                continue
            payload = json.loads(raw)
            items = extract(payload)
            if not items:
                err = f"{url} -> respons tanpa daftar negara"
                continue

            out = []
            for it in items:
                if isinstance(it, str):
                    code = it
                    name = None
                elif isinstance(it, dict):
                    code = (it.get("code") or it.get("isoCode")
                            or it.get("iso2") or it.get("country") or "")
                    name = it.get("name") or it.get("countryName")
                else:
                    continue
                code = str(code).strip().upper()
                if not (2 <= len(code) <= 3):
                    continue
                entry = {"code": code}
                if name:
                    entry["name"] = str(name)
                out.append(entry)

            seen, uniq = set(), []
            for e in out:
                if e["code"] in seen:
                    continue
                seen.add(e["code"])
                uniq.append(e)

            if len(uniq) >= 20:
                countries, src = uniq, url
                break
            err = f"{url} -> cuma {len(uniq)} negara"
        except urllib.error.HTTPError as e:
            err = f"{url} -> HTTP {e.code}"
        except Exception as e:
            err = f"{url} -> {type(e).__name__}: {e}"
        time.sleep(0.3)

    if not countries:
        print(f"[!] gagal ambil katalog: {err}", file=sys.stderr)
        # jangan hapus data lama kalau ada
        if os.path.exists(OUT):
            print("[i] data.json lama dipertahankan", file=sys.stderr)
            return 0
        print(json.dumps({"countries": [], "error": err or "tidak diketahui",
                          "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ",
                                                        time.gmtime())}))
        return 1

    doc = {
        "countries": countries,
        "total": len(countries),
        "source": src,
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=1, sort_keys=True)
        f.write("\n")

    print(f"[ok] {len(countries)} negara -> {OUT}")
    print(f"     sumber: {src}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
