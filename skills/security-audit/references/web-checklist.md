# Checklist Web (Umum, Laravel/PHP, React/Node/TS)

Daftar isi: 1. Auth & session · 2. Authorization · 3. Injection · 4. XSS/CSRF/CORS · 5. File upload · 6. API · 7. Laravel/PHP · 8. React/TypeScript · 9. Node/Express

## 1. Authentication & session
- Password di-hash dengan bcrypt/argon2 (`Hash::make`, `password_hash`), bukan md5/sha1/sha256 polos.
- Login, reset password, OTP, dan pendaftaran punya rate limit / lockout (`throttle` di Laravel, `express-rate-limit`).
- Pesan error login tidak membocorkan apakah email terdaftar (user enumeration), termasuk di "lupa password" dan lewat waktu respons.
- Token reset sekali pakai, kedaluwarsa pendek, tidak dapat ditebak, dan dibatalkan setelah dipakai.
- Session ID diganti setelah login (`session()->regenerate()`); cookie `HttpOnly`, `Secure`, `SameSite`.
- JWT: algoritma dipaksa (tolak `none`), secret kuat dan tidak hard-coded, `exp` diperiksa, ada cara mencabut (logout/ganti password).
- Token tidak disimpan di `localStorage` bila ada risiko XSS; tidak muncul di URL/log.
- Tidak ada akun default, endpoint debug, atau backdoor `?admin=1`.

## 2. Authorization (celah paling sering dan paling mahal)
- Setiap endpoint yang menerima ID (`/orders/{id}`, `?user_id=`) memeriksa kepemilikan objek, bukan hanya "sudah login" (IDOR/BOLA).
- Role/admin dicek di **server** pada setiap request; menyembunyikan tombol di UI bukan kontrol.
- Mass assignment: field seperti `role`, `is_admin`, `balance`, `price` tidak bisa diisi dari request (`$fillable` ketat, `$request->only()`, bukan `$request->all()`).
- Operasi menulis/menghapus memeriksa izin, bukan hanya membaca.
- Endpoint internal/admin/cron tidak terbuka publik tanpa autentikasi.
- Multi-tenant: query selalu di-scope ke tenant/kelas/organisasi milik user.

## 3. Injection
- SQL: tidak ada concatenation input ke query. Waspadai `DB::raw`, `whereRaw`, `orderByRaw`, `selectRaw`, `mysqli_query` dengan string, serta nama kolom/tabel dari input (tidak bisa di-bind — gunakan allowlist).
- Command: `exec`, `shell_exec`, `system`, `passthru`, `proc_open`, `child_process.exec` dengan input pengguna.
- Path traversal: input membentuk path (`../`), `include`/`require` dinamis, `readFile`, `Storage::download` tanpa normalisasi.
- NoSQL: operator (`$ne`, `$gt`) dari JSON body dipakai langsung ke query.
- Template injection: `Blade::render`, `eval`, template dari input.
- SSRF: server mengambil URL dari input (`file_get_contents($url)`, `curl`, `axios.get(url)`) tanpa allowlist host dan blokir IP internal/metadata cloud.
- Open redirect: `redirect($request->next)` tanpa validasi.
- Unsafe deserialization: `unserialize()` dari input/cookie, `pickle`.

## 4. XSS, CSRF, CORS, header
- Output di-escape sesuai konteks (HTML, atribut, JS, URL). Titik periksa: Blade `{!! !!}`, React `dangerouslySetInnerHTML`, `innerHTML`, `document.write`. Bila HTML memang harus dirender, sanitasi dengan library (DOMPurify).
- Request yang mengubah state dilindungi CSRF token (`@csrf`) atau SameSite + cek Origin untuk API berbasis cookie.
- CORS: bukan `*` bersama credentials; origin tidak dipantulkan mentah dari header `Origin`.
- Header: `Content-Security-Policy`, `X-Content-Type-Options: nosniff`, `Referrer-Policy`, `Strict-Transport-Security`, `frame-ancestors`.
- Konten pengguna (nama, pesan chat, judul) yang tampil di panel admin adalah jalur stored XSS ke admin.

## 5. File upload
- Validasi tipe dari isi file (MIME sebenarnya/ekstensi allowlist), bukan hanya `Content-Type` dari klien.
- Nama file di-generate ulang; batas ukuran dan jumlah.
- Disimpan di luar web root atau storage yang tidak mengeksekusi skrip; `.php`, `.phtml`, `.htaccess`, `.svg` (XSS) tidak lolos.
- ZIP diekstrak dengan cek path (zip slip); parser PDF/gambar diberi batas ukuran.
- File privat (rapor, bukti bayar) tidak dapat diunduh lewat URL yang bisa ditebak tanpa auth.

## 6. API
- Respons tidak membocorkan field berlebihan (hash password, token, email orang lain); gunakan Resource/DTO.
- Ada pagination dan limit; rate limit untuk endpoint mahal.
- Webhook (pembayaran, bot) memverifikasi signature dan mencegah replay.
- Error produksi tidak menampilkan stack trace, SQL, atau path server.
- Versi API lama atau endpoint yang terlupa tidak dibiarkan tanpa proteksi.

## 7. Laravel / PHP
- `.env` tidak di web root; `APP_DEBUG=false`, `APP_ENV=production`, `APP_KEY` tidak pernah di-commit.
- `php artisan route:list`: cari route tanpa middleware `auth`/`can`, `Route::any`, dan `Route::resource` yang membuka method berlebih.
- Gunakan Policy/Gate dan `authorize()`; FormRequest untuk validasi; `$guarded = []` adalah tanda bahaya.
- Eloquent aman dari SQLi bila memakai binding; periksa semua `raw`.
- `storage:link` tidak membuka file privat.
- Telescope/Debugbar/Horizon/`phpinfo()`/Adminer tidak aktif atau terbuka di production.
- `composer audit`; `composer.lock` di-commit.
- Link reset password memakai host dari `Host` header (host header poisoning): set `APP_URL`/trusted hosts.

## 8. React / TypeScript (frontend)
- Apa pun di bundle frontend (`VITE_*`, `REACT_APP_*`, `NEXT_PUBLIC_*`) **publik**. Tidak boleh ada secret privat atau kunci API berbayar (mis. LLM) di sana; pindahkan ke backend/Cloud Function/proxy.
- Route guard di komponen tidak melindungi data; server harus menolak.
- `dangerouslySetInnerHTML`, `href={userInput}` (`javascript:` URL), `target="_blank"` tanpa `rel="noopener"`.
- File dari pengguna (PDF, gambar, Excel) yang diparse: periksa ukuran dan batas; hasil parse dianggap tidak tepercaya sebelum dirender.
- Validasi klien (Zod dll.) hanya UX; validasi ulang di server.
- Source map produksi dan komentar berisi informasi internal.
- `npm audit`, lockfile di-commit, tidak ada `postinstall` mencurigakan, versi tidak `latest`/`*`.

## 9. Node/Express
- `helmet`, `express-rate-limit`, batas ukuran body.
- Prototype pollution: merge/clone objek dari input tanpa memfilter `__proto__`, `constructor`.
- ReDoS: regex rumit pada input panjang.
- `eval`, `new Function`, `vm`, `child_process` dengan input.
- Error handler tidak mengirim `err.stack` ke klien.
