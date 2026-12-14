# Ghost Proxies — Static Builder (GitHub Pages)

Generator proxy Ghost Proxies multi-key yang jalan **100% di browser**.
Tanpa server, tanpa backend, tanpa laptop nyala. Tinggal push ke GitHub → Pages.

**Kenapa bisa static?** Routing Ghost Proxies itu cuma penyusunan string:
`username` = config routing (`res_sc-us_california_los_angeles-sid-123`), `password` = API key lu.
Jadi nggak perlu server buat generate — cukup JavaScript di browser.

## Deploy ke GitHub Pages (2 menit)

```bash
cd /home/daus-node/coding/ghostproxies-pages
git init -b main
git add .
git commit -m "Ghost Proxies static builder"
git remote add origin https://github.com/<USER>/<REPO>.git
git push -u origin main
```

Lalu di GitHub: **Settings → Pages → Source: GitHub Actions**.

Live di: `https://<USER>.github.io/<REPO>/`

Workflow otomatis:
- Jalan tiap push ke `main`
- Refresh katalog negara tiap hari 03:00 UTC
- Bisa dipicu manual dari tab Actions

## Struktur

```
public/index.html              # seluruh app (HTML+CSS+JS, nol dependency)
public/data.json               # katalog 197 negara (auto-refresh)
public/.nojekyll               # biar Pages nggak nge-filter file
scripts/fetch_catalog.py       # ambil katalog dari API publik (tanpa key)
.github/workflows/deploy.yml   # build + deploy otomatis
```

## Keamanan

- **API key nggak pernah dikirim ke mana pun.** Disimpan di `localStorage` browser lu.
- Repo ini **nggak nyimpen key sama sekali** — aman dijadikan publik.
- Endpoint katalog yang dipanggil bersifat publik, nggak butuh key.
- Jangan pernah commit key ke repo. `.gitignore` udah ngeblok file `.env` dan `*.key`.

## Fitur

- **Multi-key** — simpan banyak key, label per akun, round-robin saat generate
- **Grammar lengkap** — pool × negara × state × city × ASN × sticky/TTL
- **Normalisasi otomatis** — `New York` → `newyork` (state), `Los Angeles` → `los_angeles` (city)
- **197 negara** dari katalog resmi (refresh harian)
- **Output** — URL / `host:port:user:pass` / `user:pass@host:port`, HTTP atau SOCKS5
- **Export** TXT / CSV / JSON
- **Preset** kombinasi populer sekali klik

## Batasan versi statis

Nggak ada (karena butuh backend):
- Cek proxy hidup/mati + latency
- Cek kuota GB
- Rotasi key
- Simpan key terenkripsi lintas perangkat

Buat itu semua → pakai hub versi lokal (`ghost.zaqikelutan.me`).

## Endpoint katalog

`https://ghostproxies.net/api/proxy/countries` — publik, balikin 197 negara.
Nggak terdokumentasi resmi, jadi `fetch_catalog.py` punya fallback 3 URL dan
**nggak ngehapus `data.json` lama** kalau fetch gagal.

## Referensi

- Gateway HTTP/HTTPS: `gate.ghostproxies.net:8080`
- Gateway SOCKS5: `gate.ghostproxies.net:1080` (pakai `socks5h://`)
- Docs: https://docs.ghostproxies.net
