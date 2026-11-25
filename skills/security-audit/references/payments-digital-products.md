# Pembayaran, Produk Digital, Saldo, dan Voucher

Bagian ini mencakup sistem penjualan produk digital, checkout, dompet/saldo, kupon, dan integrasi payment gateway. Prinsip utama: **server adalah satu-satunya sumber kebenaran untuk harga, status pembayaran, dan hak akses.** Apa pun yang berasal dari klien hanyalah permintaan.

Daftar isi: 1. Alur dan state pesanan · 2. Webhook/callback · 3. Harga, kupon, dan saldo · 4. Pengiriman produk digital · 5. Penyalahgunaan umum · 6. Payment gateway di Indonesia · 7. Data dan kepatuhan · 8. Pertanyaan audit cepat

## 1. Alur dan state pesanan
- Pesanan memiliki state machine yang dipaksa di server (`pending → paid → fulfilled`, `pending → expired`, `paid → refunded`). Transisi ilegal (mis. `expired → paid` tanpa verifikasi, `refunded → fulfilled`) ditolak.
- Klien tidak dapat mengubah `status`, `paid_at`, `amount`, `product_id` setelah pesanan dibuat (mass assignment, rules update Firestore).
- ID pesanan tidak berurutan dan dapat ditebak? Akses ke detail/invoice/unduhan harus memeriksa pemilik pesanan.
- Pesanan kedaluwarsa dibersihkan dan tidak bisa "dihidupkan" kembali oleh callback lama.
- Idempotensi: membuat pesanan/pembayaran dua kali karena klik ganda atau retry tidak menghasilkan dua tagihan atau dua pemenuhan.

## 2. Webhook / callback pembayaran (titik paling sering dibobol)
- **Verifikasi keaslian** setiap callback: signature/HMAC/token sesuai dokumentasi gateway, dibandingkan dengan perbandingan waktu-konstan (`hash_equals`, `crypto.timingSafeEqual`). Tanpa ini, siapa pun dapat memanggil URL callback dan menandai pesanan "paid".
- Hitung signature dari **body mentah** (raw body), bukan dari objek yang sudah di-parse ulang.
- Jangan percaya angka di callback begitu saja: cocokkan `order_id`, `amount`, `currency`, dan status dengan pesanan di database Anda; atau panggil API gateway untuk memverifikasi status (server-to-server) sebelum memenuhi pesanan.
- **Idempotent:** callback yang sama bisa datang berkali-kali (retry). Pemenuhan (kirim produk, tambah saldo) hanya sekali; gunakan unique constraint pada ID transaksi atau pengecekan status dalam transaksi DB.
- Perlindungan replay: tolak callback dengan timestamp terlalu lama bila gateway menyediakannya.
- Endpoint callback tidak boleh memerlukan login pengguna, namun tidak boleh pula menjalankan aksi lain selain memperbarui pembayaran; jangan menaruh logika admin di URL yang sama.
- Callback gagal/error tidak boleh diam-diam dianggap sukses ("fail open"); catat dan kembalikan kode yang membuat gateway mencoba lagi.
- Batasi sumber (allowlist IP gateway bila didokumentasikan) sebagai lapisan tambahan, bukan pengganti signature.
- Jangan log header/body callback lengkap bila berisi data kartu atau pribadi.

## 3. Harga, kupon, dan saldo
- Total dihitung ulang di server dari harga di database. Harga, diskon, ongkir, pajak dari klien diabaikan.
- Nilai uang disimpan sebagai integer (satuan terkecil) atau decimal, bukan float. Periksa nilai negatif, nol, dan sangat besar; jumlah item negatif atau pecahan.
- **Kupon:** batas pemakaian total dan per pengguna ditegakkan secara atomik (unique constraint/transaksi), bukan "cek lalu tulis" yang bisa diparalelkan; masa berlaku; tidak dapat ditumpuk bila tidak dimaksudkan; tidak dapat dipakai pada produk/kondisi yang dikecualikan; kode tidak mudah ditebak/di-brute force (ada rate limit).
- **Saldo/dompet:** pengurangan dilakukan dengan operasi atomik (`UPDATE ... SET saldo = saldo - ? WHERE id = ? AND saldo >= ?`, `lockForUpdate`, Firestore `runTransaction`), bukan baca-lalu-tulis. Uji dengan beberapa request paralel (double spend).
- Setiap perubahan saldo punya catatan ledger yang tidak bisa diubah pengguna (siapa, kapan, alasan, referensi pesanan).
- Refund/pembatalan membalikkan hak akses dan saldo dengan benar dan hanya sekali.

## 4. Pengiriman produk digital
- Berkas produk tidak berada di folder publik atau URL statis yang dapat ditebak (`/uploads/produk-premium.zip`). Gunakan penyimpanan privat dan unduhan melalui endpoint yang memeriksa hak akses, atau signed URL berumur pendek (menit) yang dibuat setelah verifikasi.
- Tautan unduh terikat ke pembeli/pesanan, memiliki batas jumlah unduhan atau masa berlaku bila sesuai, dan tidak dapat dipakai oleh orang lain hanya karena punya URL.
- Setelah refund/chargeback, akses dicabut (lisensi, token, entitlement).
- Kunci lisensi/serial: dibangkitkan acak yang cukup, divalidasi di server, dan tidak dapat diturunkan dari pola yang bisa ditebak.
- Watermark atau pelacakan per pembeli untuk produk bernilai tinggi (opsional, sebagai pencegah kebocoran).
- Pratinjau gratis tidak menyertakan berkas lengkap (periksa sumber halaman/bundle/network).
- Konten berbayar di frontend (soal premium, materi): jika datanya ada di bundle atau respons API publik, "paywall" hanya kosmetik.

## 5. Penyalahgunaan umum yang perlu dicek
- Memanggil endpoint "selesaikan pesanan"/"aktifkan premium" langsung tanpa pembayaran.
- Mengubah `price`/`qty` di request; mengirim `qty` negatif untuk menambah saldo.
- Memakai kupon yang sama berulang lewat request paralel.
- Membuat banyak pesanan pending untuk menghabiskan stok/kuota (stok terkunci tanpa kedaluwarsa).
- Mengakses invoice/unduhan pesanan orang lain (IDOR).
- Membuat akun baru berulang untuk trial/promo gratis.
- Mengubah email setelah membeli untuk mengambil alih akun orang lain, atau mendaftar dengan email korban yang belum terverifikasi lalu menunggu mereka membeli.
- Race antara pembatalan dan pembayaran (pesanan dibayar tepat saat kedaluwarsa).

## 6. Payment gateway di Indonesia
Cara verifikasi berbeda tiap penyedia dan dapat berubah; **selalu cocokkan dengan dokumentasi resmi versi terbaru** dan cek apakah projek menerapkannya. Pola umum yang dipakai penyedia populer:
- **Midtrans:** notifikasi berisi `signature_key` yang dihitung dari gabungan `order_id`, `status_code`, `gross_amount`, dan Server Key (hash SHA-512); verifikasi ulang di server, lalu cocokkan status (`settlement`, `capture`, `deny`, `expire`, dsb.) dan `fraud_status`. Server Key tidak boleh ada di klien; Client Key boleh.
- **Xendit:** callback memuat header token callback (callback token) yang harus dibandingkan dengan token di dashboard, serta cek ID/ status invoice.
- **Tripay:** callback ditandatangani HMAC dengan private key terhadap body mentah dan dikirim di header signature; verifikasi sebelum memproses.
- **Lainnya (DOKU, iPaymu, Duitku, QRIS dinamis, dll.):** prinsip sama: signature/secret server-side, verifikasi server-to-server, cocokkan nominal.
- Mode sandbox vs production: key, URL, dan webhook terpisah; tidak ada key production di repo; callback URL production tidak menerima callback sandbox.
- Halaman "sukses" yang diarahkan gateway (redirect) bukan bukti pembayaran; hanya callback/verifikasi server yang sah.

## 7. Data dan kepatuhan
- Jangan menyimpan nomor kartu/CVV; pakai tokenisasi/hosted payment page gateway. Data kartu yang melewati server Anda membawa kewajiban PCI yang berat.
- Simpan data pembeli seminimal mungkin (email/nomor telepon bila perlu); lindungi akses panel admin yang melihat transaksi (2FA, audit).
- Bukti pembayaran/unggahan (screenshot transfer manual): berkas privat, divalidasi, dan konfirmasi manual oleh admin tidak bisa dipicu/dipalsukan lewat endpoint publik.
- Notifikasi (email/WhatsApp) tidak mencantumkan token/tautan yang memberi akses tanpa autentikasi dan berumur panjang.

## 8. Pertanyaan audit cepat
1. Jika saya memanggil URL callback dengan body palsu, apa yang terjadi? (harus ditolak)
2. Jika saya mengubah harga di request, apakah server memakai harga saya? (tidak boleh)
3. Jika saya mengirim 20 request pembayaran/kupon/penarikan paralel, apakah hasilnya konsisten?
4. Jika saya tahu URL unduhan tapi tidak membeli, bisakah mengunduh?
5. Jika saya mengganti ID pesanan di URL, apakah melihat milik orang lain?
6. Jika callback yang sama dikirim 3 kali, apakah produk dikirim 3 kali?
7. Jika pembayaran di-refund, apakah akses dicabut?
