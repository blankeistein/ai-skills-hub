# Aplikasi Chat, Data Anak/Siswa, dan Privasi

Aplikasi yang melayani anak atau siswa, atau menyimpan pesan pribadi, perlu standar lebih ketat karena dampak kebocoran dan penyalahgunaannya lebih besar. Naikkan severity satu tingkat untuk temuan yang menyentuh data anak atau isi pesan.

Daftar isi: 1. Keamanan anak (child safety) · 2. Chat dan enkripsi end-to-end · 3. Metadata dan notifikasi · 4. Penyimpanan dan sinkronisasi · 5. Moderasi dan pelaporan · 6. Privasi dan kepatuhan · 7. Aplikasi pendidikan/ujian

## 1. Keamanan anak (child safety)
- **Siapa boleh menghubungi siapa.** Apakah orang asing bisa menemukan dan mengirim pesan ke akun anak (pencarian username/nomor, koleksi pengguna yang dapat di-list, kode undangan yang bisa ditebak)? Pola aman: hubungan harus disetujui/di-invite oleh pihak tepercaya (guru/orang tua), bukan terbuka.
- Data anak yang tampil ke pengguna lain minimal (tanpa nama lengkap, sekolah, lokasi, foto tanpa kontrol).
- Peran orang tua/guru/admin ditegakkan di server/rules, bukan hanya UI. Cek apakah anak dapat menaikkan perannya atau mengubah kelasnya sendiri.
- Tautan, gambar, dan lampiran: anak tidak dapat menerima tautan/file dari orang tak dikenal; pratinjau tidak memuat konten dari server eksternal (membocorkan IP).
- Kode undangan/kelas: panjang dan acak yang cukup, kedaluwarsa, dapat dicabut, dibatasi percobaan.
- Penghapusan akun/data: ada alurnya dan benar-benar menghapus (pesan, file, backup, log).
- Fitur lokasi, kamera, dan mikrofon: izin hanya jika perlu, dan tidak tersirat dikirim keluar.

## 2. Chat dan enkripsi end-to-end (E2EE)
Jika aplikasi mengklaim terenkripsi, tinjau apakah klaim itu benar. Pertanyaan kunci:
- **Siapa pemegang kunci?** Jika server/Firebase/pemilik dapat membaca plaintext atau memegang kunci, itu enkripsi at-rest/in-transit, bukan E2EE. Pastikan klaim di UI/README sesuai kenyataan.
- **Pembangkitan kunci:** memakai CSPRNG (`SecureRandom`, WebCrypto), bukan `Random`/`Math.random`/timestamp. Kunci tidak diturunkan dari data yang bisa ditebak (nama kelas, UID) atau password tanpa KDF kuat (PBKDF2/scrypt/argon2 dengan salt dan iterasi memadai).
- **Penyimpanan kunci:** Android Keystore (non-exportable bila mungkin), bukan SharedPreferences/file biasa; tidak ikut backup (`allowBackup`, `dataExtractionRules`); tidak dicetak ke log.
- **Pertukaran kunci:** apakah kunci publik lawan bicara diverifikasi? Jika server sekadar mengantarkan kunci publik tanpa verifikasi (fingerprint/safety number), server (atau penyerang yang menguasainya) dapat melakukan MITM.
- **Algoritma dan mode:** AES-GCM atau ChaCha20-Poly1305 (AEAD), bukan ECB/CBC tanpa MAC. **Nonce/IV tidak boleh dipakai ulang dengan kunci yang sama** (pada GCM ini bencana: membocorkan kunci autentikasi dan plaintext). Pakai IV acak 96-bit per pesan dan simpan bersama ciphertext.
- **Integritas dan konteks:** pesan terikat ke percakapan/pengirim lewat AAD agar tidak bisa dipindahkan atau dipalsukan; ada penanganan replay dan urutan (counter/ID pesan unik).
- **Grup dan perubahan anggota:** anggota yang dikeluarkan tidak boleh tetap membaca pesan baru (rotasi kunci); anggota baru tidak otomatis membaca riwayat kecuali disengaja.
- **Multi-perangkat dan pemulihan:** bagaimana kunci berpindah antar perangkat? Backup kunci berada di mana dan siapa yang bisa membukanya?
- Jangan menciptakan protokol kripto sendiri bila bisa memakai library teruji (libsodium/Tink, Signal protocol/MLS). Menyusun primitif sendiri adalah tanda risiko tinggi.

## 3. Metadata dan notifikasi
- Isi pesan dalam notifikasi push (FCM payload) sering lewat server Google/Apple sebagai plaintext; kirim notifikasi generik atau enkripsi payload.
- Metadata (siapa bicara dengan siapa, kapan, ukuran, status online/typing, `lastSeen`) tetap bocor ke server dan mungkin ke pengguna lain. Batasi siapa yang boleh melihat presence.
- Nama file asli dan pratinjau gambar yang dikirim tanpa dienkripsi.
- Screenshot dan recent apps: `FLAG_SECURE` pada layar percakapan bila sesuai kebutuhan.
- Salinan data: clipboard, keyboard cache, log, dan crash report (Crashlytics/Sentry) tidak boleh berisi isi pesan.

## 4. Penyimpanan dan sinkronisasi
- Pesan lokal (Room/SQLite) dienkripsi (SQLCipher atau enkripsi per kolom) bila klaimnya privat; dihapus saat logout/hapus akun.
- Aturan Firestore/RTDB untuk pesan: hanya anggota percakapan yang dapat `read`/`create`; `update`/`delete` dibatasi ke pengirim dan field tertentu; pengirim di dokumen (`senderId`) dipaksa sama dengan `request.auth.uid`; timestamp dari `request.time`.
- Daftar anggota percakapan disimpan dan divalidasi di tempat yang tidak dapat diubah anggota biasa (mis. hanya admin/Cloud Function).
- Sinkronisasi offline: pesan yang tertunda tidak boleh melewati validasi hanya karena dibuat saat offline; urutan dan duplikasi ditangani (ID idempoten).
- Lampiran di Cloud Storage: path terikat percakapan, rules membatasi pembaca, URL bertoken tidak dibagikan luas, ukuran dan tipe dibatasi, dipindai/divalidasi bila memungkinkan.
- Hapus untuk semua: apakah benar-benar menghapus data (dan lampiran) di server dan perangkat lain, atau hanya menyembunyikan?

## 5. Moderasi dan pelaporan
- Ada cara melaporkan, memblokir, dan menyenyapkan pengguna; laporan sampai ke pihak yang berwenang (guru/admin).
- Batas laju pesan dan ukuran, serta penyaringan tautan/kata untuk lingkungan anak, sebagai pertahanan terhadap spam dan grooming.
- Audit: aksi admin/guru (menghapus pesan, mengeluarkan anggota, melihat data) tercatat.
- Jangan simpan bukti moderasi lebih lama atau lebih luas dari yang diperlukan.

## 6. Privasi dan kepatuhan
Catatan: ini panduan teknis, bukan nasihat hukum. Untuk Indonesia, rujuk teks resmi UU No. 27 Tahun 2022 tentang Pelindungan Data Pribadi (UU PDP) dan aturan turunannya, dan pertimbangkan konsultasi hukum bila aplikasi dipakai luas.
- **Minimisasi data:** kumpulkan hanya yang perlu. Tinjau setiap field di `users`/profil: apakah benar-benar dipakai?
- **Dasar pemrosesan dan persetujuan:** data anak memerlukan perlakuan khusus, umumnya persetujuan orang tua/wali. Periksa apakah ada alur persetujuan dan pencatatannya.
- **Hak subjek data:** akses, koreksi, penghapusan; adakah mekanisme dan prosesnya.
- **Pihak ketiga:** ke mana data mengalir (analytics, crashlytics, layanan LLM/OCR, email, SMS)? Data anak dikirim ke layanan eksternal harus disadari dan disetujui; nonaktifkan analytics/iklan berbasis identitas pada aplikasi anak.
- **Retensi:** berapa lama data dan log disimpan; ada penghapusan otomatis.
- **Insiden:** punya rencana pemberitahuan kebocoran (siapa yang menghubungi pengguna/otoritas, dalam berapa lama menurut ketentuan yang berlaku).
- **Kebijakan privasi dan konsistensi:** apa yang dijanjikan di kebijakan privasi/UI harus cocok dengan perilaku sebenarnya (mis. klaim "terenkripsi", "tidak dibagikan").

## 7. Aplikasi pendidikan/ujian
- Soal, kunci jawaban, dan skor tidak ada di respons atau bundle yang dapat dilihat siswa sebelum waktunya; skor dihitung/divalidasi di server.
- Batas waktu dan percobaan ditegakkan di server; jawaban dapat dikirim ulang atau diubah setelah waktu habis?
- Akses data siswa dibatasi per kelas/guru; ekspor nilai/rapor memerlukan otorisasi dan tercatat.
- Pemrosesan lembar jawaban/PDF dari pengguna (OMR, ekstraksi soal): perlakukan file sebagai input tidak tepercaya (ukuran, jumlah halaman, tipe), dan hasil pembacaan harus divalidasi sebelum memengaruhi nilai.
- Akun anak dibuat oleh sekolah/guru, bukan pendaftaran terbuka; reset password dikendalikan guru/orang tua.
