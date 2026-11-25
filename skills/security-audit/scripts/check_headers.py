#!/usr/bin/env python3
"""
check_headers.py - periksa header keamanan, flag cookie, dan kebocoran file umum pada
SITUS MILIK SENDIRI (defensif). Hanya request GET biasa; tidak ada payload serangan.

  python check_headers.py https://situsku.example                 # header + cookie + redirect HTTP->HTTPS
  python check_headers.py https://situsku.example --cors-test     # tambah uji refleksi CORS (1 request dengan Origin palsu)
  python check_headers.py https://situsku.example --probe-sensitive   # ~10 GET ke path umum (.env, .git, dll.)

JANGAN gunakan pada situs yang bukan milik Anda atau tanpa izin tertulis.
"""
import argparse, sys, urllib.error, urllib.parse, urllib.request

UA = {"User-Agent": "security-audit/1.0 (self-check)"}

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k): return None

def fetch(url, headers=None, follow=True, timeout=10, maxbytes=4096):
    h = dict(UA); h.update(headers or {})
    opener = urllib.request.build_opener() if follow else urllib.request.build_opener(NoRedirect)
    try:
        r = opener.open(urllib.request.Request(url, headers=h), timeout=timeout)
        return r.status, r.headers, r.read(maxbytes), r.geturl()
    except urllib.error.HTTPError as e:
        return e.code, e.headers, (e.read(maxbytes) if e.fp else b""), url
    except Exception as e:
        return None, {}, str(e).encode(), url

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("url"); ap.add_argument("--cors-test", action="store_true")
    ap.add_argument("--probe-sensitive", action="store_true")
    a = ap.parse_args()
    u = urllib.parse.urlparse(a.url)
    if u.scheme not in ("http", "https") or not u.netloc: sys.exit("URL harus diawali http:// atau https://")
    base = f"{u.scheme}://{u.netloc}"
    status, h, _, final = fetch(a.url)
    if status is None: sys.exit("Gagal terhubung: " + _.decode(errors="ignore"))
    hl = {k.lower(): v for k, v in h.items()}
    print(f"# Pemeriksaan {a.url}  (status {status}, URL akhir {final})\n")

    findings = []   # (severity, pesan)
    https = final.startswith("https://")
    if not https: findings.append(("High", "Situs dilayani lewat HTTP tanpa TLS."))
    if https and "strict-transport-security" not in hl: findings.append(("Medium", "Tidak ada HSTS (Strict-Transport-Security)."))
    csp = hl.get("content-security-policy")
    if not csp: findings.append(("Medium", "Tidak ada Content-Security-Policy."))
    elif "unsafe-inline" in csp or "unsafe-eval" in csp: findings.append(("Low", "CSP memakai 'unsafe-inline/unsafe-eval' (melemahkan proteksi XSS)."))
    if "x-content-type-options" not in hl: findings.append(("Low", "Tidak ada X-Content-Type-Options: nosniff."))
    if "x-frame-options" not in hl and not (csp and "frame-ancestors" in csp): findings.append(("Low", "Tidak ada proteksi clickjacking (X-Frame-Options / frame-ancestors)."))
    if "referrer-policy" not in hl: findings.append(("Low", "Tidak ada Referrer-Policy."))
    for hn in ("server", "x-powered-by", "x-aspnet-version"):
        v = hl.get(hn)
        if v and any(ch.isdigit() for ch in v): findings.append(("Low", f"Header {hn} membocorkan versi: {v}"))
    cookies = h.get_all("Set-Cookie") if hasattr(h, "get_all") else None
    for c in cookies or []:
        low = c.lower(); name = c.split("=", 1)[0]
        miss = [f for f, k in (("Secure", "secure"), ("HttpOnly", "httponly"), ("SameSite", "samesite")) if k not in low]
        if miss: findings.append(("Medium" if "secure" in miss or "httponly" in miss else "Low", f"Cookie `{name}` tanpa: {', '.join(miss)}."))

    if https:
        s, hh, _, _ = fetch("http://" + u.netloc + "/", follow=False)
        loc = (hh.get("Location") or "") if hh else ""
        if s not in (301, 302, 307, 308) or not loc.startswith("https://"):
            findings.append(("Medium", f"HTTP tidak dialihkan ke HTTPS (status {s})."))

    if a.cors_test:
        _, ch, _, _ = fetch(a.url, headers={"Origin": "https://origin-uji.invalid"})
        acao = {k.lower(): v for k, v in ch.items()}.get("access-control-allow-origin", "")
        acac = {k.lower(): v for k, v in ch.items()}.get("access-control-allow-credentials", "")
        if acao == "https://origin-uji.invalid": findings.append(("High" if acac.lower() == "true" else "Medium", "CORS memantulkan Origin sembarang" + (" dengan credentials=true." if acac.lower() == "true" else ".")))
        elif acao == "*": findings.append(("Low", "CORS mengizinkan semua origin (*). Aman hanya untuk API publik tanpa kredensial."))

    if a.probe_sensitive:
        print("Memeriksa ~10 path umum pada host ini (hanya GET, isi tidak ditampilkan)...\n")
        checks = [
            ("/.env", lambda b, ct: b"=" in b and b"<html" not in b.lower()),
            ("/.git/HEAD", lambda b, ct: b.startswith(b"ref:")),
            ("/.git/config", lambda b, ct: b"[core]" in b),
            ("/phpinfo.php", lambda b, ct: b"phpinfo" in b.lower()),
            ("/info.php", lambda b, ct: b"phpinfo" in b.lower()),
            ("/storage/logs/laravel.log", lambda b, ct: b"local.ERROR" in b or b"production.ERROR" in b or b"[20" in b[:8]),
            ("/composer.json", lambda b, ct: b'"require"' in b),
            ("/.DS_Store", lambda b, ct: b.startswith(b"\x00\x00\x00\x01Bud1")),
            ("/server-status", lambda b, ct: b"Apache Server Status" in b),
            ("/backup.zip", lambda b, ct: b.startswith(b"PK")),
        ]
        for path, looks in checks:
            s, ph, body, _ = fetch(base + path, follow=False, maxbytes=2048)
            ct = (ph.get("Content-Type") or "") if ph else ""
            if s == 200 and looks(body, ct): findings.append(("Critical" if path in ("/.env", "/.git/config", "/backup.zip") else "High", f"`{path}` dapat diakses publik."))

    order = {"Critical": 0, "High": 1, "Medium": 2, "Low": 3}
    if not findings: print("Tidak ada masalah pada pemeriksaan ini. (Bukan jaminan keamanan situs.)")
    for sev, msg in sorted(findings, key=lambda x: order[x[0]]): print(f"- [{sev}] {msg}")
    print("\nCatatan: pemeriksaan pasif/ringan; tidak menggantikan review kode dan konfigurasi.")

if __name__ == "__main__":
    main()
