# Bug, Glitch, dan Kesalahan Logika yang Berdampak Keamanan

Bug fungsional sering menjadi celah. Tinjau dengan pertanyaan "apa yang terjadi kalau pengguna melakukan hal yang tidak diharapkan?"

Daftar isi: 1. Race condition & konsistensi · 2. Manipulasi state & alur · 3. Validasi & edge case · 4. Bisnis (pembayaran, kuota, voucher) · 5. Sinkronisasi & offline (mobile/Firebase) · 6. Ketahanan & abuse · 7. Cara menguji

## 1. Race condition dan konsistensi
- Pola "baca → cek → tulis" tanpa transaksi/lock (cek saldo lalu kurangi; cek stok lalu pesan; cek voucher belum dipakai lalu tandai). Dua request bersamaan lolos keduanya (double spend). Solusi: transaksi DB + `lockForUpdate`, `UPDATE ... WHERE saldo >= x` atomik, Firestore `runTransaction`, unique constraint, idempotency key.
- Klik ganda/retry jaringan membuat order, pembayaran, atau pesan ganda.
- Increment dilakukan di klien (`count = count + 1` dari nilai yang dibaca) alih-alih `FieldValue.increment` / operasi atomik.
- Job/queue/cloud function tereksekusi lebih dari sekali (at-least-once delivery): apakah idempoten?
- TOCTOU pada file: cek izin/tipe lalu pakai pada waktu berbeda.

## 2. Manipulasi state dan alur
- Langkah wajib (verifikasi email, pembayaran, persetujuan) dapat dilewati dengan memanggil endpoint langkah berikutnya langsung.
- Status dapat diubah mundur/lompat (`pending → paid → refunded → paid`); tidak ada state machine yang dipaksa di server.
- Parameter yang seharusnya hanya server yang menentukan (`price`, `discount`, `role`, `status`, `owner_id`, `score`) diterima dari klien.
- Token/URL yang sekali pakai bisa dipakai ulang (replay); tautan pembayaran/unduhan tidak terikat ke pemilik.
- Cache/CDN menyimpan respons yang spesifik user (cache poisoning/leak antar user).

## 3. Validasi dan edge case
- Angka negatif, nol, sangat besar, desimal, `NaN`, overflow, presisi float untuk uang (gunakan integer/decimal).
- String kosong, sangat panjang, Unicode/emoji, karakter kontrol, spasi, perbedaan huruf besar-kecil pada email/username (duplikasi akun `A@x.com` vs `a@x.com`).
- Array/objek dikirim ketika string diharapkan (`?id[]=1`); tipe longgar (`==` di PHP/JS, magic hash `0e...`).
- Tanggal/zona waktu: kedaluwarsa dihitung dengan zona berbeda; waktu dari klien dipercaya.
- Pagination `limit=-1` / `limit=100000`; pencarian dengan wildcard mahal.
- Null/undefined tidak ditangani sehingga crash atau melewati pengecekan (`if (user.role !== 'banned')` ketika `role` undefined).

## 4. Bisnis: pembayaran, kuota, voucher, skor
- Total dihitung di klien; server tidak menghitung ulang dari harga di database.
- Webhook pembayaran tidak diverifikasi signature/amount/currency/order ID; status "paid" dapat dipalsukan.
- Kupon dapat ditumpuk, dipakai berulang, atau melebihi batas; refund/pembatalan tidak membatalkan akses produk digital.
- Produk digital: tautan unduh dapat dibagikan, tidak terikat pembeli; akses tidak dicabut setelah refund.
- Kuota gratis/trial dapat di-reset dengan membuat akun baru atau menghapus data lokal.
- Sistem ujian/penilaian (mis. lembar jawaban, OMR, soal): hasil/skor dikirim dari klien; kunci jawaban terdapat di respons/bundle; waktu ujian hanya dikontrol di klien; jawaban dapat dikirim ulang setelah waktu habis.
- Fitur berbayar (LLM/OCR/SMS) tanpa kuota per user → penyalahgunaan memboroskan biaya.

## 5. Sinkronisasi dan offline (mobile / Firebase)
- Konflik tulis dari dua perangkat (last-write-wins menimpa data); pesan hilang/duplikat saat offline → online.
- Aturan keamanan hanya efektif saat online; data lokal yang diedit saat offline lalu disinkronkan dapat melewati validasi klien — validasi harus di rules/server.
- Listener tidak dilepas (kebocoran memori/biaya baca), query tanpa batas membaca seluruh koleksi (biaya + kebocoran).
- Perubahan akun (ganti password, cabut akses, hapus anggota kelas) tidak mencabut sesi/token/akses di perangkat lain.
- Penghapusan data: data lama (pesan, file, backup) benar-benar terhapus, atau hanya di UI?

## 6. Ketahanan dan abuse
- Tidak ada rate limit pada: login, OTP, kirim pesan, pencarian, upload, endpoint AI/OCR → brute force, spam, denial of wallet.
- Operasi berat (parsing PDF besar, regex, loop panjang) dapat dipicu pengguna anonim → DoS.
- Input membuat query/pekerjaan tak terbatas (N+1, `SELECT *` tanpa limit).
- Konten buatan pengguna tanpa moderasi/pelaporan (penting pada aplikasi anak): spam, tautan berbahaya, data pribadi.
- Penanganan error yang menelan exception sehingga kegagalan keamanan (otorisasi gagal) diam-diam dianggap sukses ("fail open").

## 7. Cara menguji (di lokal/staging milik sendiri)
- Buat dua akun biasa (A dan B) + satu admin; coba akses objek A memakai sesi B untuk setiap endpoint (cek IDOR).
- Ulangi request dengan: ID orang lain, field tambahan (`role`, `price`), nilai negatif/ekstrem, tipe data berbeda, tanpa token, token kedaluwarsa.
- Kirim request yang sama secara paralel (beberapa kali) untuk melihat race condition pada saldo/kupon.
- Matikan jaringan di tengah proses (pembayaran, upload, sinkron) lalu hidupkan lagi.
- Untuk Firebase, gunakan Emulator Suite + `@firebase/rules-unit-testing` untuk menguji rules sebagai: tidak login, user A, user B, admin.
