# Contoh Laporan (acuan gaya dan kedalaman)

Contoh fiktif untuk menunjukkan tingkat detail yang diharapkan. Sesuaikan isi dengan temuan nyata; jangan menyalin temuan yang tidak ada di projek.

---

# Laporan Audit Keamanan — Toko Materi Belajar (web Laravel + app Android + Firebase)

## Ringkasan
- **Cakupan:** kode `app/`, `routes/`, `firestore.rules`, `AndroidManifest.xml`, `.env.example`, konfigurasi Nginx. Tidak diperiksa: rules yang sudah ter-deploy di konsol Firebase, konfigurasi server aktual, perilaku runtime.
- **Stack:** Laravel 10, MySQL, Firebase (Auth, Firestore), Android Kotlin/Compose, payment gateway Midtrans.
- **Hasil:** 1 Critical, 2 High, 2 Medium, 1 Low.
- **Perbaiki lebih dulu:** (1) rules Firestore terbuka, (2) callback pembayaran tanpa verifikasi, (3) unduhan produk bisa ditebak URL-nya.
- **Rantai serangan terburuk:** orang tanpa akun dapat menandai pesanan "paid" lewat callback palsu (SEC-02) lalu mengunduh produk lewat URL statis (SEC-03) → pembelian gratis massal.

## Temuan

### [SEC-01] Firestore rules mengizinkan baca-tulis untuk semua — Critical
- **Lokasi:** `firestore.rules:3`
- **Keyakinan:** Terkonfirmasi di file repo; **perlu dicek** bahwa rules yang ter-deploy sama.
- **Penjelasan:** `allow read, write: if true;` pada `match /{document=**}` membuat seluruh database terbuka tanpa login. Konfigurasi Firebase klien bersifat publik sehingga siapa pun dapat memanggilnya.
- **Skenario penyalahgunaan:** pihak luar membaca koleksi `users` (email, nomor telepon), `orders`, dan menulis dokumen `users/{uid}` dengan `role: "admin"`.
- **Dampak:** kebocoran dan manipulasi seluruh data pengguna dan pesanan.
- **Perbaikan:** ganti dengan aturan per koleksi (pemilik saja, pembatasan field pada update, penutup default `if false`). Contoh ada di `fix-snippets.md` bagian 3.
- **Cara verifikasi:** uji dengan Emulator Suite sebagai anonim, user A, user B; pastikan akses silang dan perubahan `role` ditolak.

### [SEC-02] Callback Midtrans tidak memverifikasi signature — High
- **Lokasi:** `app/Http/Controllers/PaymentCallbackController.php:18-41`
- **Keyakinan:** Terkonfirmasi.
- **Penjelasan:** controller langsung memperbarui `orders.status` dari `order_id` dan `transaction_status` di body tanpa memeriksa `signature_key` atau mencocokkan `gross_amount`.
- **Skenario penyalahgunaan:** siapa pun yang mengetahui format URL dapat mengirim POST dengan status `settlement` untuk pesanan miliknya yang belum dibayar.
- **Dampak:** pembayaran dapat dilewati; kerugian langsung.
- **Perbaikan:** verifikasi signature dengan `hash_equals`, cocokkan nominal dengan pesanan, dan buat pemenuhan idempotent dalam transaksi (`fix-snippets.md` bagian 2).
- **Cara verifikasi:** kirim callback dengan signature salah (harus 403) dan callback sah dua kali (produk dikirim sekali).

### [SEC-03] Berkas produk berada di URL publik yang dapat ditebak — High
- **Lokasi:** `app/Http/Controllers/ProductController.php:77` (`Storage::disk('public')->put(...)`), `public/storage/produk/`
- **Keyakinan:** Terkonfirmasi.
- **Penjelasan:** ZIP produk berbayar disimpan di disk publik dengan nama berdasarkan slug produk.
- **Skenario penyalahgunaan:** menebak `/storage/produk/<slug>.zip` dan mengunduh tanpa membeli.
- **Dampak:** produk berbayar tidak terlindungi.
- **Perbaikan:** pindahkan ke disk privat, sajikan lewat endpoint yang memeriksa pembelian (atau signed URL temporer), dan rotasi nama berkas yang sudah terlanjur publik.
- **Cara verifikasi:** akses URL lama harus 404/403; unduhan hanya berhasil untuk pembeli.

### [SEC-04] Tidak ada rate limit pada login dan reset password — Medium
- **Lokasi:** `routes/web.php:12-14`
- **Keyakinan:** Terkonfirmasi.
- **Perbaikan:** `throttle:5,1` pada route login/reset; pesan error generik untuk email tidak terdaftar.

### [SEC-05] `android:allowBackup="true"` dan komponen exported tanpa kebutuhan — Medium
- **Lokasi:** `AndroidManifest.xml:9`, `:21`
- **Keyakinan:** Terkonfirmasi (konfigurasi); dampak bergantung pada data yang disimpan lokal.
- **Perbaikan:** `allowBackup="false"` (atau aturan ekstraksi data), `exported="false"` pada `ShareReceiverActivity` bila hanya dipakai internal.

### [SEC-06] Header keamanan belum ada — Low
- **Lokasi:** konfigurasi Nginx
- **Perbaikan:** tambahkan header standar dan `server_tokens off` (`fix-snippets.md` bagian 7).

## Bug dan glitch non-security
- Kupon dapat dipakai dua kali jika dua request datang bersamaan (cek-lalu-tulis tanpa transaksi) di `CouponService.php:34`. Ini juga masalah finansial; tangani dengan unique constraint pada `(coupon_id, user_id)`.
- Tombol "Bayar" tidak dinonaktifkan setelah klik pertama; klik ganda membuat dua pesanan pending.

## Yang sudah baik
- Password di-hash dengan bcrypt; `$fillable` dipakai pada model `User`.
- `APP_DEBUG=false` pada `.env.example` production, dan query memakai Eloquent/binding.

## Catatan dan hal yang tidak dapat diperiksa
- Rules Firestore yang ter-deploy, pembatasan API key di Google Cloud Console, dan izin file di server tidak dapat dilihat dari repo.
- Belum ada pengujian runtime; temuan "Kemungkinan/Perlu dicek" butuh pembuktian di staging.

## Urutan perbaikan yang disarankan
1. Perketat Firestore rules dan uji dengan emulator (hari ini).
2. Verifikasi signature callback dan idempotensi (hari ini).
3. Pindahkan berkas produk ke penyimpanan privat dan rotasi nama berkas.
4. Rate limit login/reset; perbaiki race pada kupon.
5. Hardening Android dan header server.
