#!/usr/bin/env python3
"""
quick_scan.py - pemindai statis cepat untuk review keamanan (defensif).

Mencari POLA yang patut diperiksa (secret, fungsi berbahaya, misconfig) di
direktori projek milik sendiri. Hasilnya adalah petunjuk, BUKAN temuan final:
setiap hit harus divalidasi manual (source -> sink, kontrol lain yang menutupi).
Nilai secret otomatis di-mask pada output.

Pemakaian:
  python quick_scan.py <direktori> [--format md|json] [--max-per-rule 25]
"""
import argparse, json, os, re, sys
from collections import defaultdict

SKIP_DIRS = {".git", "node_modules", "vendor", "build", "dist", ".gradle", ".idea",
             "__pycache__", ".next", ".cache", "storage", "bootstrap", ".dart_tool", "Pods"}
SKIP_EXT = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".pdf", ".zip", ".jar", ".apk",
            ".aab", ".so", ".woff", ".woff2", ".ttf", ".eot", ".mp3", ".mp4", ".keystore",
            ".jks", ".lock", ".map", ".min.js", ".class", ".dex", ".bin", ".svg"}
MAX_BYTES = 1_000_000

# (id, kategori, severity_awal, regex, deskripsi, ext_filter atau None)
R = []
def rule(rid, cat, sev, pat, desc, exts=None, flags=re.I):
    R.append((rid, cat, sev, re.compile(pat, flags), desc, exts))

PHP = {".php"}; JS = {".js", ".jsx", ".ts", ".tsx", ".mjs", ".vue"}
AND = {".kt", ".java", ".xml", ".gradle", ".kts"}

# --- Secret ---
rule("SEC-AWS", "Secret", "High", r"AKIA[0-9A-Z]{16}", "Kemungkinan AWS access key")
rule("SEC-GAPI", "Secret", "Medium", r"AIza[0-9A-Za-z\-_]{35}", "Google/Firebase API key (publik tapi harus dibatasi; cek apakah kunci server)")
rule("SEC-PRIVKEY", "Secret", "Critical", r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----", "Private key di dalam repo")
rule("SEC-SVCACCT", "Secret", "Critical", r'"type"\s*:\s*"service_account"', "File service account (Admin SDK) di repo")
rule("SEC-GITHUB", "Secret", "High", r"gh[pousr]_[A-Za-z0-9]{36,}", "Token GitHub")
rule("SEC-SLACK", "Secret", "High", r"xox[baprs]-[A-Za-z0-9-]{10,}", "Token Slack")
rule("SEC-SKKEY", "Secret", "High", r"\bsk-[A-Za-z0-9_\-]{20,}", "Kemungkinan API key (LLM/payment)")
rule("SEC-HARDPW", "Secret", "Medium",
     r"""(?:password|passwd|secret|api[_-]?key|token|jwt[_-]?secret)\s*[:=]\s*['"][^'"\s]{6,}['"]""",
     "Credential hard-coded (cek apakah placeholder)")
rule("SEC-ENVFILE", "Secret", "Medium", r"^(?:DB_PASSWORD|APP_KEY|JWT_SECRET|STRIPE_SECRET|MAIL_PASSWORD)\s*=\s*\S+",
     "Nilai secret di file env (jangan di-commit)", {".env", ".example", ""} )

# --- Injection / eksekusi ---
rule("PHP-EXEC", "Injection", "High", r"\b(?:eval|exec|shell_exec|system|passthru|proc_open|popen)\s*\(", "Eksekusi kode/perintah (cek asal argumen)", PHP)
rule("PHP-UNSER", "Injection", "High", r"\bunserialize\s*\(", "unserialize pada data tidak tepercaya", PHP)
rule("PHP-RAWSQL", "Injection", "High", r"(?:DB::raw|whereRaw|orderByRaw|selectRaw|havingRaw|mysqli_query|->query)\s*\(", "Query raw (cek binding)", PHP)
rule("PHP-SQLCONCAT", "Injection", "High", r"""(?:SELECT|INSERT|UPDATE|DELETE)\b[^;\n]*['"]\s*\.\s*\$""", "SQL dirangkai dengan variabel", PHP)
rule("PHP-SUPERGLOBAL", "Injection", "Medium", r"\$_(?:GET|POST|REQUEST|COOKIE)\[", "Input langsung dari superglobal", PHP)
rule("PHP-INCLUDE", "Injection", "High", r"\b(?:include|require)(?:_once)?\s*\(?\s*\$", "include/require dinamis (LFI/RFI)", PHP)
rule("PHP-WEAKHASH", "Crypto", "Medium", r"\b(?:md5|sha1)\s*\(", "Hash lemah (jangan untuk password)", PHP)
rule("PHP-MASSASSIGN", "Authz", "Medium", r"\$guarded\s*=\s*\[\s*\]|->(?:create|update|fill)\(\s*\$request->all\(\)", "Mass assignment", PHP)
rule("BLADE-UNESC", "XSS", "Medium", r"\{!!.*!!\}", "Output Blade tanpa escape", {".php"})
rule("PHP-UPLOAD", "Upload", "Medium", r"move_uploaded_file|->move\(|->store(?:As)?\(", "Titik upload file (cek validasi tipe/nama/lokasi)", PHP)
rule("PHP-DEBUG", "Config", "Medium", r"APP_DEBUG\s*=\s*true|display_errors\s*=\s*(?:1|On)|phpinfo\s*\(", "Debug aktif / phpinfo", None)
rule("JS-EVAL", "Injection", "High", r"\beval\s*\(|new Function\s*\(", "eval / new Function", JS)
rule("JS-XSS", "XSS", "Medium", r"dangerouslySetInnerHTML|\.innerHTML\s*=|document\.write\s*\(|v-html", "Sink XSS", JS)
rule("JS-EXEC", "Injection", "High", r"child_process|\bexec(?:Sync)?\s*\(", "Eksekusi perintah (Node)", JS)
rule("JS-TOKENSTORE", "Data exposure", "Medium", r"(?:localStorage|sessionStorage)\.setItem\([^)]*(?:token|jwt|auth|password)", "Token di web storage", JS)
rule("JS-RANDOM", "Crypto", "Medium", r"Math\.random\(\)[^\n]*(?:token|id|key|otp|code|secret)|(?:token|otp|key|secret)[^\n]*Math\.random\(\)", "Math.random untuk nilai keamanan", JS)
rule("JS-PUBLICENV", "Data exposure", "Medium", r"(?:VITE_|REACT_APP_|NEXT_PUBLIC_)\w*(?:SECRET|PRIVATE|SERVICE|ADMIN|GEMINI|OPENAI|ANTHROPIC|API_KEY)\w*", "Variabel env publik yang namanya mengindikasikan secret (masuk bundle!)", None)
rule("JS-TLSOFF", "Config", "High", r"rejectUnauthorized\s*:\s*false|NODE_TLS_REJECT_UNAUTHORIZED\s*=\s*['\"]?0", "Verifikasi TLS dimatikan")
rule("CORS-ANY", "Config", "Medium", r"Access-Control-Allow-Origin['\"]?\s*[:,]\s*['\"]\*|origin\s*:\s*['\"]\*['\"]|allowed_origins['\"]?\s*=>\s*\[\s*['\"]\*", "CORS terbuka untuk semua origin")
rule("TARGET-BLANK", "XSS", "Low", r"target=[\"']_blank[\"'](?![^>]*noopener)", "target=_blank tanpa rel=noopener", JS | {".html", ".php"})

# --- Android ---
rule("AND-CLEARTEXT", "Config", "High", r'usesCleartextTraffic\s*=\s*"true"', "Trafik HTTP diizinkan", AND)
rule("AND-DEBUGGABLE", "Config", "High", r'android:debuggable\s*=\s*"true"', "debuggable=true", AND)
rule("AND-BACKUP", "Config", "Medium", r'android:allowBackup\s*=\s*"true"', "allowBackup=true (data app dapat diambil lewat backup)", AND)
rule("AND-EXPORTED", "Authz", "Medium", r'android:exported\s*=\s*"true"', "Komponen exported (cek permission & kebutuhan)", AND)
rule("AND-WORLD", "Data exposure", "High", r"MODE_WORLD_(?:READABLE|WRITEABLE)", "File world-accessible", AND)
rule("AND-WEBVIEW", "XSS", "Medium", r"addJavascriptInterface|setJavaScriptEnabled\(\s*true|setAllowUniversalAccessFromFileURLs|setAllowFileAccess\(\s*true", "Konfigurasi WebView berisiko", AND)
rule("AND-TRUSTALL", "Config", "Critical", r"X509TrustManager|HostnameVerifier\s*\{?\s*(?:_|\w+)?\s*->?\s*true|onReceivedSslError|ALLOW_ALL_HOSTNAME_VERIFIER", "Kemungkinan validasi sertifikat dimatikan (cek isi)", AND)
rule("AND-LOGSENS", "Data exposure", "Medium", r"Log\.[dviwe]\([^)]*(?:password|token|secret|otp|key)", "Log berisi data sensitif", AND)
rule("AND-PREFS", "Data exposure", "Medium", r"putString\([^)]*(?:token|password|secret)", "Data sensitif di SharedPreferences biasa (cek enkripsi)", AND)
rule("AND-WEAKCRYPTO", "Crypto", "Medium", r'Cipher\.getInstance\(\s*"(?:AES|DES|AES/ECB[^"]*|DES[^"]*)"|MessageDigest\.getInstance\(\s*"(?:MD5|SHA-?1)"', "Algoritma/mode lemah", AND)

# --- Firebase / rules ---
rule("FB-OPEN", "Authz", "Critical", r"allow\s+(?:read\s*,\s*write|read|write|create|update|delete|list|get)[^;\n]*:\s*if\s+true", "Firestore/Storage rules terbuka untuk semua")
rule("FB-RTDB-OPEN", "Authz", "Critical", r'"\.(?:read|write)"\s*:\s*(?:true|"true")', "RTDB rules terbuka untuk semua")
rule("FB-AUTHONLY", "Authz", "High", r"allow\s+[^;\n]*:\s*if\s+request\.auth\s*!=\s*null\s*;", "Hanya cek login (semua user login bisa akses). Cek kepemilikan/role")
rule("FB-WILDCARD", "Authz", "Medium", r"match\s*/\{(?:document|path)=\*\*\}", "Wildcard rules luas (cek cakupan)")

# --- LLM / AI di sisi klien ---
rule("LLM-CLIENT", "Data exposure", "High", r"generativelanguage\.googleapis\.com|api\.openai\.com|api\.anthropic\.com|new GoogleGenerativeAI\(|new GoogleGenAI\(|new OpenAI\(", "Pemanggilan API LLM dari kode klien? (kunci akan ada di bundle/APK; pindahkan ke backend)", JS | AND)
rule("FB-ANON", "Authz", "Low", r"signInAnonymously|signInAnonymous", "Auth anonim dipakai: pastikan rules tidak hanya mengecek auth != null", JS | AND)
rule("PHP-SSRF", "Injection", "Medium", r"(?:file_get_contents|curl_init|Http::(?:get|post)|fopen)\s*\(\s*\$", "Fetch URL dari variabel (SSRF jika dari input)", PHP)

# --- Infra ---
rule("INF-777", "Config", "Medium", r"chmod\s+(?:-R\s+)?0?777", "Permission 777")
rule("INF-ENVDOCKER", "Secret", "Medium", r"^\s*(?:ENV|ARG)\s+\w*(?:SECRET|PASSWORD|TOKEN|KEY)\w*\s*=?\s*\S+", "Secret di Dockerfile (tersimpan di layer image)", {".dockerfile", ""})
rule("INF-ROOT", "Config", "Low", r"^\s*USER\s+root\b", "Container berjalan sebagai root", {".dockerfile", ""})
rule("INF-BIND", "Config", "Low", r"(?:bind-address|listen|host)\s*[=:]\s*['\"]?0\.0\.0\.0", "Bind ke semua interface (cek firewall)")
rule("INF-HTTP", "Config", "Low", r"['\"]http://(?!localhost|127\.0\.0\.1|10\.0\.2\.2|0\.0\.0\.0|www\.w3\.org|schemas\.android\.com)[\w.\-]+", "URL HTTP non-TLS", JS | AND | PHP)

SENSITIVE_FILES = [".env", ".env.local", ".env.production", "id_rsa", "serviceAccountKey.json",
                   "service-account.json", "google-services.json", "keystore.properties",
                   "local.properties", ".htpasswd", "phpinfo.php", "dump.sql", "backup.sql"]

WEBHOOK_NAME = re.compile(r"(?:callback|webhook|notify|notification|ipn)", re.I)
VERIFY_HINT = re.compile(r"signature|hmac|hash_equals|timingSafeEqual|verify|x-callback-token|server_key|serverkey", re.I)

SEV_ORDER = {"Critical": 0, "High": 1, "Medium": 2, "Low": 3, "Info": 4}

def mask(line, aggressive=False):
    # token terkenal selalu di-mask; untuk kategori Secret, semua string kutip panjang ikut di-mask
    line = re.sub(r"(AKIA|AIza|ghp_|gho_|xox[baprs]-|sk-)[A-Za-z0-9_\-]{6,}", lambda m: m.group(1) + "****", line)
    if aggressive:
        line = re.sub(r"""(['"])([^'"\s]{6,})(['"])""", lambda m: m.group(1) + m.group(2)[:2] + "****" + m.group(3), line)
        line = re.sub(r"(=\s*)(\S{6,})$", lambda m: m.group(1) + m.group(2)[:2] + "****", line.strip())
    return line.strip()[:200]

def ext_of(name):
    low = name.lower()
    if low.endswith(".min.js"): return ".min.js"
    if low in ("dockerfile",) or low.endswith(".dockerfile"): return ".dockerfile"
    base, ext = os.path.splitext(low)
    if low.startswith(".env"): return ".env" if low == ".env" else ".example" if "example" in low else ".env"
    return ext

def scan(root, max_per_rule):
    hits = defaultdict(list); counts = defaultdict(int); files_scanned = 0; sensitive = []; webhooks = []
    for dp, dns, fns in os.walk(root):
        dns[:] = [d for d in dns if d not in SKIP_DIRS]
        for fn in fns:
            path = os.path.join(dp, fn); rel = os.path.relpath(path, root)
            if fn in SENSITIVE_FILES or fn.startswith(".env"):
                sensitive.append(rel)
            ext = ext_of(fn)
            if ext in SKIP_EXT: continue
            try:
                if os.path.getsize(path) > MAX_BYTES: continue
                with open(path, "r", encoding="utf-8", errors="ignore") as f:
                    lines = f.readlines()
            except OSError:
                continue
            files_scanned += 1
            if ext in (PHP | JS | {".kt", ".java", ".py"}) and WEBHOOK_NAME.search(fn):
                if not VERIFY_HINT.search("".join(lines)):
                    webhooks.append(rel)
            for rid, cat, sev, rx, desc, exts in R:
                if exts is not None and ext not in exts: continue
                for i, line in enumerate(lines, 1):
                    if len(line) > 2000: continue
                    if rx.search(line):
                        counts[rid] += 1
                        if len(hits[rid]) < max_per_rule:
                            hits[rid].append({"file": rel, "line": i, "snippet": mask(line, aggressive=(cat == "Secret"))})
    return hits, counts, files_scanned, sensitive, webhooks

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("root"); ap.add_argument("--format", choices=["md", "json"], default="md")
    ap.add_argument("--max-per-rule", type=int, default=25)
    a = ap.parse_args()
    if not os.path.isdir(a.root):
        sys.exit(f"Bukan direktori: {a.root}")
    hits, counts, n, sensitive, webhooks = scan(a.root, a.max_per_rule)
    meta = {r[0]: r for r in R}
    rows = sorted(hits, key=lambda k: (SEV_ORDER[meta[k][2]], k))
    if a.format == "json":
        out = {"files_scanned": n, "sensitive_files": sensitive, "webhook_without_verification_hint": webhooks,
               "findings": [{"rule": k, "category": meta[k][1], "severity": meta[k][2],
                             "description": meta[k][4], "total_hits": counts[k], "hits": hits[k]} for k in rows]}
        print(json.dumps(out, indent=2, ensure_ascii=False)); return
    print(f"# Quick Scan — {os.path.abspath(a.root)}\n")
    print(f"File dipindai: {n}. Semua hasil adalah **petunjuk** yang perlu divalidasi manual; nilai secret di-mask.\n")
    if sensitive:
        print("## File sensitif ada di projek (pastikan tidak di-commit/tidak publik)")
        for s in sorted(sensitive): print(f"- `{s}`")
        print()
    if webhooks:
        print("## Heuristik: file callback/webhook tanpa indikasi verifikasi signature")
        for w in sorted(webhooks): print(f"- `{w}` (periksa: apakah keaslian callback diverifikasi? lihat references/payments-digital-products.md)")
        print()
    if not rows:
        print("Tidak ada pola yang cocok. Ini tidak berarti projek aman: lanjutkan review manual (auth, otorisasi, logika bisnis, rules).")
        return
    for k in rows:
        _, cat, sev, _, desc, _ = meta[k]
        extra = f" (menampilkan {len(hits[k])} dari {counts[k]})" if counts[k] > len(hits[k]) else ""
        print(f"## [{sev}] {k} — {desc}{extra}")
        print(f"Kategori: {cat}\n")
        for h in hits[k]: print(f"- `{h['file']}:{h['line']}` → `{h['snippet']}`")
        print()

if __name__ == "__main__":
    main()
