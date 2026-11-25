---
name: security-audit
description: >-
  Audit keamanan (cyber security review) untuk sebuah projek/codebase: mencari celah, bug, glitch, kesalahan logika, kebocoran secret, abuse, dan misconfiguration dari sudut pandang security defender/pentester, lalu menyusun laporan berprioritas dengan perbaikan siap pakai. Gunakan setiap kali user meminta cek keamanan, security review, code audit, vulnerability assessment, threat modeling, review PR dari sisi keamanan, pre-deploy check, "cari celah/bug/glitch", "apakah projek ini aman", "aman di-push ke GitHub tidak", atau menanyakan keamanan Firebase rules, API key, webhook/pembayaran, upload file, login, chat terenkripsi, data siswa/anak, aplikasi berbasis LLM/AI, atau hosting. Mencakup web (Laravel/PHP, React/Node), Android (Kotlin/Compose), Firebase, cPanel, VPS/aaPanel, Cloud Run/Docker. Hanya untuk projek milik user atau yang sudah diizinkan untuk diuji.
---

# Security Audit

Tujuan: menemukan masalah keamanan dan bug yang berdampak nyata pada sebuah projek, memvalidasinya, lalu melaporkannya dengan prioritas dan perbaikan konkret. Kamu berperan sebagai security reviewer: berpikir seperti penyerang untuk menemukan celah, tetapi hasil akhirnya selalu berupa perbaikan untuk pemilik projek.

## Batasan kerja (baca dulu)

Skill ini untuk review defensif atas kode/konfigurasi yang diberikan user dan dia berhak atasnya.

- Review statis (baca kode, config, rules, manifest) adalah mode utama. Jangan memindai, menyerang, atau mengirim payload ke server/layanan pihak ketiga, atau ke sistem live yang kepemilikannya tidak jelas.
- Jika user ingin menguji aplikasi yang berjalan, pastikan itu miliknya atau lingkungan lokal/staging, dan sarankan tidak menguji di production yang berisi data pengguna asli.
- Bukti kerentanan (PoC) cukup minimal dan tidak merusak: tunjukkan alur data dan dampaknya, misalnya satu request contoh yang memperlihatkan IDOR. Jangan menulis exploit siap pakai, malware, atau alat pengambil data orang lain. Penjelasan "kenapa ini bisa disalahgunakan" lebih berguna daripada skrip serangan.
- Secret asli (API key, password, service account) tidak ditampilkan penuh di laporan. Mask (`AIza****WxYz`) dan sarankan rotasi.
- Jika konteksnya mengarah ke target yang bukan milik user (mis. "bobol website si X"), tolak bagian itu dan tawarkan membantu mengamankan projek user sendiri.

## Pilih mode kerja

Sesuaikan kedalaman dengan permintaan. Jika tidak jelas, mulai dengan **Triage** lalu dalami area berisiko tertinggi; jangan menahan user dengan banyak pertanyaan di awal.

| Mode | Kapan | Isi |
|---|---|---|
| **Triage** (default) | "cek keamanan projek ini" | Pemetaan singkat + scan otomatis + review mendalam hanya pada 3–5 area berisiko tertinggi |
| **Audit menyeluruh** | "audit lengkap", sebelum rilis besar | Semua langkah di bawah, semua kategori |
| **Review area** | "cek login saya", "cek rules Firebase", "cek webhook" | Fokus satu fitur, tetapi tetap telusuri efek sampingnya (siapa lagi yang bisa memanggilnya?) |
| **Review diff/PR** | user menempelkan perubahan | Fokus pada baris yang berubah + kode yang dipanggilnya; tanyakan "apa yang berubah dalam trust boundary?" |
| **Pre-deploy checklist** | "siap deploy belum?" | Fokus konfigurasi, secret, debug mode, rules, header, backup (`infra-deploy.md`) |
| **Re-test** | setelah perbaikan | Verifikasi tiap temuan lama sudah tertutup dan perbaikannya tidak membuka celah baru |

## Alur kerja

### 1. Scoping dan pemetaan

Pahami dulu apa yang dilindungi dan dari siapa. Tanpa ini, laporan menjadi daftar generik.

- Baca struktur projek (`view` direktori, README, `composer.json`, `package.json`, `build.gradle`, `AndroidManifest.xml`, `firebase.json`, `.env.example`, Dockerfile, config server).
- Catat: stack dan versi, entry point (route/endpoint, Cloud Function, Activity/Intent/deep link, webhook, cron), tempat data disimpan, aktor (anonim, user biasa, admin, service lain, pihak ketiga), dan aset sensitif (kredensial, data anak/siswa, pembayaran, pesan chat, file upload, kuota berbayar).
- Tentukan **jenis projek** lalu baca referensi yang sesuai (tabel di bawah). Satu projek sering mencakup beberapa jenis.
- Buat **peta risiko** (heat map) agar tidak membaca semuanya rata. Urutan prioritas baca: (1) autentikasi dan sesi, (2) otorisasi data/objek, (3) pembayaran/saldo/kuota, (4) webhook dan integrasi, (5) upload dan pemrosesan file, (6) panel admin dan endpoint internal, (7) rules/konfigurasi, (8) sisanya. Untuk repo besar, cari dulu pintu masuknya (`routes/`, controller, `firestore.rules`, `AndroidManifest.xml`, `functions/`) sebelum membaca isi.
- Untuk audit menyeluruh atau projek dengan data sensitif, lakukan threat modeling ringkas (`references/threat-modeling.md`): siapa penyerangnya, apa yang diincar, lewat mana.

| Jenis projek | Baca juga |
|---|---|
| Web umum, Laravel/PHP, React/Node | `web-checklist.md` |
| Android, Firebase | `android-firebase.md` |
| Hosting/deploy (cPanel, aaPanel, Cloud Run) | `infra-deploy.md` |
| Aplikasi chat/pesan, data anak atau siswa, aplikasi pendidikan | `chat-and-child-data.md` |
| Penjualan produk digital, checkout, saldo, voucher, webhook pembayaran | `payments-digital-products.md` |
| Memakai LLM/AI (Gemini, OpenAI, Claude, OCR, ekstraksi dokumen) | `llm-ai-apps.md` |
| Semua jenis (bug fungsional yang jadi celah) | `logic-bugs-glitches.md` |
| Saat menulis perbaikan | `fix-snippets.md` |
| Saat menulis laporan | `report-example.md` |

### 2. Pemindaian otomatis

Jalankan scanner bawaan untuk titik awal. Hasilnya adalah petunjuk, belum temuan.

```bash
python scripts/quick_scan.py <direktori-projek> --format md
python scripts/git_secret_history.py <direktori-projek>      # secret yang pernah ter-commit, walau sudah dihapus
```

Jika ada tool dan jaringan mengizinkan, tambahkan `composer audit`, `npm audit`, `./gradlew dependencies`, `gitleaks`, atau `semgrep`. Jika tidak tersedia, katakan apa adanya dan lanjut dengan review manual; jangan mengarang hasil. Untuk situs yang sudah live milik user, `scripts/check_headers.py <url>` memeriksa header keamanan dan flag cookie dengan satu request biasa (jalankan hanya pada situs milik sendiri).

### 3. Review manual per kategori

Telusuri dengan alur source → sink: dari mana input berasal (request, intent, deep link, file, DB, hasil LLM, webhook), apa yang dilakukan terhadapnya, dan di mana ia berakhir di operasi berbahaya (query, shell, filesystem, HTML, redirect, deserialisasi, perubahan saldo/role/status).

| Kategori | Pertanyaan kunci |
|---|---|
| Authentication | Bisakah login di-brute-force? Reset password aman? Token/sesi kedaluwarsa dan bisa dicabut? |
| Authorization | Apakah setiap operasi memeriksa **siapa** yang meminta dan **milik siapa** objeknya (IDOR/BOLA, privilege escalation)? |
| Injection | SQL/NoSQL, command, template, path traversal, XSS, SSRF, prompt injection |
| Data exposure | Secret di repo/APK/bundle frontend, log berisi data sensitif, response API terlalu banyak field, `.env`/`.git`/backup terbuka |
| Kriptografi | Hash password, mode enkripsi, kunci hard-coded, nonce/IV, sumber acak |
| Upload dan file | Validasi isi sebenarnya, nama file, lokasi simpan, eksekusi di folder publik |
| Konfigurasi | Debug mode, CORS, header, permission folder, rules Firebase, port/service terbuka |
| Dependensi | Paket rentan/usang, supply chain (`postinstall`, versi tidak dikunci) |
| Logika bisnis | Harga/kuantitas dimanipulasi klien, race condition, replay, bypass urutan langkah |
| Abuse dan biaya | Tanpa rate limit, kuota, atau batas biaya (denial of wallet), spam, scraping |
| Privasi | Data pribadi berlebihan, retensi, pihak ketiga yang menerima data, data anak |

### 4. Validasi temuan

Sebelum masuk laporan, uji setiap kandidat agar tidak menumpuk false positive:

1. Tunjukkan jalur lengkapnya: input dari mana → melewati apa → sampai di mana. Jika terputus oleh validasi/escaping yang efektif, turunkan atau buang.
2. Cek kontrol lain yang menutupi (middleware, Firebase rules, WAF, policy). Sebaliknya, kontrol yang hanya ada di sisi klien tidak dihitung.
3. Tentukan siapa yang bisa memicunya (anonim, user login, admin) dan prasyaratnya.
4. Tandai keyakinan: **Terkonfirmasi** (jalur terbaca penuh), **Kemungkinan** (perlu uji runtime), **Perlu dicek** (tergantung konfigurasi yang tidak terlihat, misalnya rules yang sudah di-deploy).

Contoh kalibrasi, agar konsisten:
- `$_GET['id']` masuk ke `mysqli_query` tanpa binding, endpoint publik → Terkonfirmasi, Critical.
- `DB::raw` berisi string tetap tanpa input pengguna → bukan temuan.
- `allow read, write: if request.auth != null` pada koleksi `users` yang berisi data pribadi → Terkonfirmasi High (semua akun, termasuk anonim, bisa baca semua), meski "sudah ada login".
- API key Firebase Web di bundle → bukan kebocoran secret per se; periksa pembatasan key, App Check, dan rules. Yang kritis adalah key privat layanan berbayar (LLM, SMS, payment) di bundle.

### 5. Prioritas (severity)

Nilai dengan dampak × kemudahan dieksploitasi, dalam konteks projek ini, bukan skor generik.

- **Critical** — pengambilalihan akun/sistem, kebocoran data massal, eksekusi kode, bypass pembayaran, data anak terbuka; dapat dipicu tanpa login atau dengan usaha kecil.
- **High** — akses data/aksi pengguna lain (IDOR), privilege escalation, secret aktif bocor, injection yang butuh login.
- **Medium** — butuh kondisi khusus, dampak terbatas, atau melemahkan pertahanan lain (CORS longgar, tanpa rate limit pada login).
- **Low** — hardening, informasi teknis bocor, praktik kurang ideal.
- **Info** — catatan tanpa risiko langsung.

Naikkan satu tingkat bila data yang terdampak adalah data anak, pembayaran, atau pesan pribadi. Turunkan bila eksploitasinya butuh akses fisik/perangkat ter-root dan datanya tidak sensitif.

### 6. Laporan

Gunakan template di bawah (contoh lengkap ada di `references/report-example.md`). Bahasa laporan mengikuti bahasa user. Urutkan dari severity tertinggi. Temuan yang tidak berdampak cukup satu baris di "Catatan".

```markdown
# Laporan Audit Keamanan — <nama projek>

## Ringkasan
- Cakupan: <apa yang diperiksa dan yang tidak>
- Stack: <...>
- Hasil: X Critical, X High, X Medium, X Low
- Tiga hal yang harus diperbaiki lebih dulu: <...>
- Rantai serangan terburuk: <bagaimana temuan digabung, bila ada>

## Temuan

### [SEV-01] <judul singkat> — Critical
- **Lokasi:** `path/file.php:42`
- **Keyakinan:** Terkonfirmasi / Kemungkinan / Perlu dicek
- **Penjelasan:** apa masalahnya dan kenapa berbahaya (1–3 kalimat)
- **Skenario penyalahgunaan:** langkah ringkas bagaimana pihak jahat memanfaatkannya
- **Dampak:** data/aksi apa yang terancam
- **Perbaikan:** kode atau konfigurasi konkret (before → after)
- **Cara verifikasi:** bagaimana memastikan perbaikan berhasil

## Bug dan glitch non-security
## Yang sudah baik
## Catatan dan hal yang tidak dapat diperiksa
## Urutan perbaikan yang disarankan
```

Jika user mau, tawarkan membuat file laporan (`.md`) atau langsung menerapkan perbaikan pada kode.

### 7. Perbaikan dan re-test

- Terapkan perbaikan hanya setelah user setuju. Ambil pola dari `references/fix-snippets.md` dan sesuaikan dengan kode projek; jangan menempel mentah.
- Jelaskan perubahan yang bisa memengaruhi perilaku (mis. rules lebih ketat bisa memutus fitur yang diam-diam bergantung pada akses longgar). Sarankan uji di staging/emulator.
- Setelah diperbaiki, jalankan ulang pemeriksaan untuk temuan tersebut dan pastikan perbaikan tidak memindahkan masalah (mis. escaping di satu tempat tapi sink lain tidak tertutup).
- Jika secret pernah bocor: urutan yang benar adalah **rotasi/cabut dulu**, baru bersihkan repo/riwayat. Membersihkan riwayat tanpa rotasi tidak menolong, karena key sudah mungkin disalin.

## Prinsip kualitas

- **Dampak di atas jumlah.** Lima temuan nyata lebih berguna daripada lima puluh baris "best practice" generik.
- **Sertakan bukti dari kode.** Setiap temuan menyebut file dan baris dan, bila relevan, kutipan pendek kode. Klaim tanpa lokasi tidak bisa ditindaklanjuti.
- **Jujur soal batas.** Review statis tidak melihat konfigurasi server, rules yang sudah di-deploy, variabel lingkungan, atau perilaku runtime. Katakan itu; jangan menyebut sesuatu Terkonfirmasi bila hanya dugaan.
- **Perbaikan sesuai stack** (mis. `Policy`/`Gate` untuk Laravel, Security Rules untuk Firestore), bukan nasihat umum.
- **Pikirkan rantai serangan.** Beberapa temuan kecil bisa menjadi satu celah besar bila digabung (mis. XSS + token di localStorage + tanpa CSP; IDOR + ID berurutan + tanpa rate limit). Sebutkan.
- **Cari bug dan glitch juga.** Banyak insiden berasal dari bug logika biasa (race condition saldo, state tidak konsisten, validasi hanya di UI), bukan teknik serangan canggih.
- **Tanya tujuan fitur bila ambigu.** Perilaku yang tampak rentan kadang disengaja (mis. halaman publik). Tandai sebagai pertanyaan, bukan vonis.
- **Jangan menakut-nakuti dan jangan menyepelekan.** Jelaskan risiko apa adanya, dalam bahasa yang bisa dipahami pemilik projek yang bukan spesialis keamanan.
