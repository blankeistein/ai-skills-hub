# Checklist Infrastruktur dan Deploy

Daftar isi: 1. Umum · 2. cPanel/shared hosting · 3. VPS (aaPanel/Linux) · 4. Cloud Run/Docker · 5. Secret & CI/CD · 6. Logging, backup, monitoring

## 1. Umum
- HTTPS dipaksa (redirect + HSTS), sertifikat valid, TLS lama (1.0/1.1) dimatikan.
- Hanya port yang perlu yang terbuka; layanan internal (database, Redis, panel admin) tidak mendengarkan di `0.0.0.0` ke publik.
- Pesan error, direktori listing, dan banner versi tidak membocorkan informasi.
- File yang tidak boleh publik: `.env`, `.git/`, `composer.json/lock`, `*.sql`, `*.bak`, `*.zip`, `phpinfo.php`, `storage/logs`, `node_modules/.cache`. Periksa apakah bisa diakses dari URL (dan apakah ada di folder `public_html`).

## 2. cPanel / shared hosting
- Document root mengarah ke folder `public` (Laravel), bukan ke root projek. Jika terpaksa di `public_html`, blokir akses ke `.env`, `vendor`, `storage` lewat `.htaccess`.
- Izin file: file 644, folder 755; tidak ada `777`. Folder upload tidak mengeksekusi PHP (`php_flag engine off` / `.htaccess` deny).
- Versi PHP terkini yang didukung; fungsi berbahaya (`exec`, `system`, `shell_exec`, `passthru`) dinonaktifkan di `disable_functions` bila tidak dipakai.
- Akun cPanel, FTP, dan database memakai password unik; FTP tidak anonim; SSH key bila ada; 2FA cPanel.
- Database user hanya punya hak yang diperlukan; remote MySQL tidak terbuka bebas.
- Backup otomatis tidak tersimpan di folder web yang dapat diunduh (`backup-*.tar.gz` di `public_html`).
- Cron job dan skrip instalasi (`install.php`, `setup/`, `phpmyadmin` lama) dihapus setelah selesai.

## 3. VPS (aaPanel / Linux)
- Panel admin (aaPanel) tidak memakai port/entrance default yang mudah ditebak; login panel dibatasi IP/2FA; kredensial default diganti.
- SSH: login root dimatikan, memakai key, `PasswordAuthentication no`, fail2ban/rate limit, port tidak default bukan pengganti kontrol lain.
- Firewall (ufw/security group) default-deny; hanya 80/443 dan SSH terbatas. Database/Redis hanya `127.0.0.1` atau jaringan privat.
- Nginx: tidak ada `autoindex on`, `server_tokens off`, blokir dotfile, batasi `client_max_body_size`, proxy ke backend tidak membuka header internal.
- Update OS/paket rutin (`unattended-upgrades`), layanan yang tidak dipakai dimatikan.
- Aplikasi tidak berjalan sebagai root; user terpisah per aplikasi.
- Reverse proxy/Cloudflare: IP asli server tidak mudah ditemukan, atau server hanya menerima trafik dari proxy.

## 4. Cloud Run / Docker
- Image dasar kecil dan terbaru; tidak menjalankan sebagai root (`USER`); tidak menyalin `.env`, `.git`, kunci ke image (periksa `.dockerignore`). Multi-stage build agar tool build tidak ikut.
- Secret lewat Secret Manager/env runtime, bukan `ENV`/`ARG` di Dockerfile (tersimpan di layer image).
- Service account Cloud Run memakai prinsip least privilege (bukan Editor/Owner default).
- Ingress dan autentikasi: service yang hanya untuk internal tidak diset `--allow-unauthenticated`; service publik punya rate limit dan batas instance/konkurensi supaya biaya tidak meledak.
- Health/debug endpoint tidak membocorkan informasi; metadata server tidak dapat dijangkau lewat SSRF.

## 5. Secret dan CI/CD
- Cari secret di riwayat Git, bukan hanya di commit terakhir (`git log -p -S 'AIza'`, `gitleaks detect`). Jika ada yang pernah bocor, **rotasi**; menghapus file tidak cukup.
- `.gitignore` mencakup `.env*`, kunci, `*.jks`, service-account JSON, `google-services.json` bila berisi kunci tak terbatas.
- Pipeline CI (GitHub Actions dll.): secret tidak dicetak ke log, aksi pihak ketiga dipin ke commit SHA, token punya izin minimum, PR dari fork tidak mengakses secret.
- Akses ke repo, hosting, console cloud, domain/registrar, email pemulihan dilindungi 2FA.

## 6. Logging, backup, monitoring
- Log tidak berisi password, token, isi pesan, data pribadi anak; akses ke log dibatasi.
- Backup rutin, terenkripsi, tersimpan terpisah, dan pernah diuji dipulihkan.
- Ada alert untuk lonjakan error, tagihan cloud, login gagal massal, dan perubahan rules/konfigurasi.
- Rencana respons insiden minimal: siapa yang dihubungi, cara rotasi secret, cara mematikan layanan cepat.
