#!/usr/bin/env python3
"""
git_secret_history.py - cari secret yang pernah ter-commit di riwayat Git (defensif).

Menghapus file/secret dari versi terbaru TIDAK menghapusnya dari riwayat. Skrip ini
memindai baris yang DITAMBAHKAN di seluruh riwayat (semua branch), lalu memberi tahu:
  - di commit mana pertama kali masuk,
  - apakah nilainya masih ada di HEAD,
  - file sensitif apa saja yang pernah di-commit.
Nilai secret tidak pernah dicetak penuh (di-mask). Untuk repo milik sendiri.

Pemakaian: python git_secret_history.py <direktori-repo> [--max 60]
"""
import argparse, os, re, subprocess, sys

PATTERNS = [
    ("AWS access key", r"AKIA[0-9A-Z]{16}"),
    ("Google API key", r"AIza[0-9A-Za-z\-_]{35}"),
    ("Private key", r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----"),
    ("Service account JSON", r'"private_key_id"\s*:\s*"[0-9a-f]{20,}"'),
    ("GitHub token", r"gh[pousr]_[A-Za-z0-9]{36,}"),
    ("Slack token", r"xox[baprs]-[A-Za-z0-9-]{10,}"),
    ("Stripe live key", r"[sr]k_live_[0-9A-Za-z]{16,}"),
    ("Midtrans server key", r"(?:SB-)?Mid-server-[0-9A-Za-z_\-]{16,}"),
    ("Xendit key", r"xnd_(?:development|production)_[0-9A-Za-z]{20,}"),
    ("API key bergaya sk-", r"\bsk-[A-Za-z0-9_\-]{20,}"),
    ("Password/secret hard-coded", r"""(?:password|passwd|secret|api[_-]?key|token)\s*[:=]\s*['"]([^'"\s]{8,})['"]"""),
    ("Env secret", r"^(?:DB_PASSWORD|APP_KEY|JWT_SECRET|MAIL_PASSWORD|STRIPE_SECRET)\s*=\s*(\S{6,})"),
]
COMPILED = [(n, re.compile(p, re.I)) for n, p in PATTERNS]
SENSITIVE_NAMES = re.compile(
    r"(?:^|/)(?:\.env(?:\..+)?|id_rsa|id_ed25519|.*\.(?:pem|p12|pfx|jks|keystore)|"
    r"serviceAccount.*\.json|service-account.*\.json|.*-firebase-adminsdk-.*\.json|"
    r"keystore\.properties|\.htpasswd|.*\.sql|.*backup.*\.(?:zip|tar|gz))$", re.I)
EXAMPLE_HINT = re.compile(r"example|sample|dummy|changeme|your[_-]?|xxxx|\*\*\*|placeholder|<.*>", re.I)

def run(root, *args):
    return subprocess.run(["git", "-C", root, *args], capture_output=True, text=True, errors="ignore")

def mask(v):
    return (v[:4] + "****" + v[-2:]) if len(v) > 8 else "****"

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("root"); ap.add_argument("--max", type=int, default=60)
    a = ap.parse_args()
    if run(a.root, "rev-parse", "--git-dir").returncode != 0:
        sys.exit("Bukan repositori Git.")
    proc = subprocess.Popen(
        ["git", "-C", a.root, "log", "--all", "-p", "-U0", "--no-color", "--no-ext-diff",
         "--pretty=format:@@COMMIT %h %ad %s", "--date=short"],
        stdout=subprocess.PIPE, text=True, errors="ignore")
    commit = date = fname = ""; found = {}   # (nama, nilai) -> info; commit lama menimpa yang baru
    for line in proc.stdout:
        if line.startswith("@@COMMIT "):
            parts = line.rstrip("\n").split(" ", 3); commit, date = parts[1], parts[2]; fname = ""; continue
        if line.startswith("+++ b/"): fname = line[6:].strip(); continue
        if not line.startswith("+") or line.startswith("+++") or len(line) > 2000: continue
        body = line[1:]
        for name, rx in COMPILED:
            m = rx.search(body)
            if not m: continue
            val = m.group(1) if m.groups() else m.group(0)
            if EXAMPLE_HINT.search(val): continue
            found[(name, val)] = {"commit": commit, "date": date, "file": fname}
    proc.wait()

    names = run(a.root, "log", "--all", "--name-only", "--pretty=format:").stdout.splitlines()
    sens = sorted({n for n in names if n and SENSITIVE_NAMES.search(n)})
    deleted_in_head = [n for n in sens if not os.path.exists(os.path.join(a.root, n))]

    print(f"# Git History Secret Scan — {os.path.abspath(a.root)}\n")
    if sens:
        print("## File sensitif yang pernah ada di riwayat")
        for n in sens:
            tag = "sudah dihapus dari HEAD, tetap ada di riwayat" if n in deleted_in_head else "masih ada di working tree"
            print(f"- `{n}` ({tag})")
        print()
    if not found:
        print("Tidak ada pola secret yang cocok pada baris yang ditambahkan. (Ini bukan jaminan; pola terbatas.)")
        return
    print(f"## Kandidat secret ({len(found)} unik; nilai di-mask)\n")
    shown = 0
    for (name, val), info in sorted(found.items(), key=lambda kv: kv[1]["date"]):
        if shown >= a.max: print(f"... {len(found) - shown} lainnya tidak ditampilkan (--max)"); break
        still = run(a.root, "grep", "-q", "-F", "--", val, "HEAD").returncode == 0
        status = "MASIH ADA di HEAD" if still else "hanya di riwayat"
        print(f"- **{name}** `{mask(val)}` — pertama masuk di `{info['commit']}` ({info['date']}), file `{info['file']}` — {status}")
        shown += 1
    print("\nLangkah: validasi tiap kandidat (bisa saja placeholder), **rotasi** yang asli terlebih dulu, baru bersihkan riwayat (lihat references/fix-snippets.md bagian 8).")

if __name__ == "__main__":
    main()
