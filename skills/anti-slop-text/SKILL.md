---
name: anti-slop-text
description: Menulis dan merapikan teks yang dibaca orang agar singkat, jelas, dan tidak terasa buatan AI (AI slop). Berlaku untuk teks tampilan aplikasi dan web (judul, tombol, pesan error, halaman kosong, notifikasi, onboarding), landing page, deskripsi produk, artikel, email, dan caption. Gunakan skill ini setiap kali membuat atau mengubah UI, halaman, atau konten yang berisi teks, meskipun user tidak menyebut soal teksnya. Gunakan juga ketika user bilang teksnya terlalu ramai, terlalu panjang, bertele-tele, kaku, lebay, terlalu teknis, susah dipahami orang awam, "kayak tulisan AI", atau minta microcopy, UX writing, copywriting, humanize, plain language, dan sederhanakan bahasa. Tidak untuk komentar kode atau dokumentasi teknis yang pembacanya developer, kecuali diminta.
---

# Anti-Slop Text

Teks yang baik membuat pembaca paham dalam sekali baca, lalu tahu harus melakukan apa. Dua masalah yang paling sering muncul di teks buatan AI: **terlalu banyak** dan **terlalu teknis**.

Tulis dalam bahasa yang dipakai produk atau user. Aturan di bawah berlaku untuk bahasa apa pun.

## Aturan utama

1. **Mulai dari tanpa teks.** Tambahkan teks hanya kalau pembaca akan bingung atau salah langkah tanpanya. Judul "Pesanan" tidak butuh subjudul "Lihat dan kelola semua pesanan Anda di sini".
2. **Satu bagian, satu pesan.** Kalau ada dua pesan, pilih yang lebih penting atau pisahkan.
3. **Pakai kata sehari-hari.** Ukurannya: apakah orang yang belum pernah memakai aplikasi ini langsung paham? Kalau istilah teknis harus dipakai, jelaskan sekali dengan singkat.
4. **Tulis manfaatnya, bukan cara kerjanya.** "Tetap bisa dipakai tanpa internet", bukan "Arsitektur offline-first dengan sinkronisasi lokal".
5. **Sebut hal nyata, bukan pujian.** Kata seperti "inovatif", "powerful", dan "seamless" bisa ditempel ke produk apa pun, jadi tidak memberi tahu apa-apa.
6. **Jangan mengarang.** Angka, testimoni, jumlah pengguna, dan janji harus berasal dari user atau proyek. Kalau belum ada, buang klaimnya atau tandai `[ISI: ...]`.
7. **Singkat tidak boleh menghilangkan hal penting.** Pertahankan harga, syarat, risiko, peringatan, dan akibat yang tidak bisa dibatalkan.

## Langkah kerja

### 1. Kenali pembacanya
Cari tahu siapa yang membaca, di mana, dan apa yang ingin mereka lakukan. Simpulkan dari proyek kalau bisa. Kalau tidak jelas, anggap pembacanya orang awam.

Istilah yang wajar untuk pembacanya boleh tetap dipakai. Akuntan paham "jurnal", developer paham "API key".

Kalau proyek punya panduan gaya, daftar istilah, atau `DESIGN.md`, ikuti itu lebih dulu.

### 2. Tulis atau potong
Untuk teks baru, tulis versi terpendek yang masih jelas. Untuk teks lama, kerjakan berurutan:

1. **Hapus** yang mengulang judul, menjelaskan hal yang sudah terlihat, atau hanya basa-basi.
2. **Ganti** istilah teknis dan kata klise. Lihat [daftar kata](./references/daftar-kata.md).
3. **Pendekkan** kalimat yang tersisa.

Patokan panjang, bukan batas mutlak:

| Bagian | Patokan |
|---|---|
| Tombol | 1-3 kata, diawali kata kerja: "Simpan", "Bayar sekarang" |
| Judul halaman atau kartu | 2-6 kata |
| Judul utama landing page | maks. 10 kata |
| Teks pendukung | 1 kalimat, maks. 20 kata |
| Pesan error | 1-2 kalimat: apa yang terjadi, lalu apa yang harus dilakukan |
| Halaman kosong | 1 kalimat dan 1 tombol |
| Notifikasi | 1 kalimat, hal terpenting di depan |
| Paragraf artikel | 2-4 kalimat |

### 3. Buang ciri khas tulisan AI
- Pembuka kosong: "Di era digital saat ini", "Selamat datang di solusi terbaik untuk"
- Pola "Bukan sekadar X, tapi Y"
- Selalu tiga serangkai: "Cepat, aman, dan andal"
- Emoji di setiap judul atau poin
- Label kecil di atas setiap judul bagian: "FITUR UNGGULAN", "KENAPA KAMI"
- Tanda pisah panjang (—) dan cetak tebal di mana-mana
- Semua hal dijadikan daftar poin atau kartu, padahal cukup satu kalimat
- Penutup yang mengulang isi: "Kesimpulannya", "Dengan demikian"
- Nada berlebihan: tanda seru beruntun, "Yeay!", "Luar biasa!"

Satu ciri yang muncul sekali belum tentu salah. Masalahnya kalau menumpuk. Jangan menggantinya dengan salah ketik atau bahasa gaul yang dipaksakan supaya "terasa manusia".

### 4. Periksa sebelum selesai
Baca ulang seluruh teks dalam satu halaman, bukan per kalimat. Layar bisa terasa ramai walaupun tiap kalimatnya pendek.

- [ ] Kalau teks ini dihapus, apakah pembaca kehilangan sesuatu? Kalau tidak, hapus.
- [ ] Apakah orang awam paham tanpa bertanya?
- [ ] Apakah satu hal selalu disebut dengan satu nama? Jangan campur "Akun", "Profil", dan "Member".
- [ ] Apakah sapaan konsisten? Pilih "Anda" atau "kamu", jangan dicampur.
- [ ] Apakah tombol menyebut apa yang akan terjadi, bukan "OK" atau "Submit"?
- [ ] Apakah semua fakta punya sumber, dan arti aslinya tidak berubah?

## Saat mengubah teks di dalam kode
- Ubah hanya teks yang tampil. Jangan ubah nama variabel, key terjemahan, atau placeholder seperti `{name}` dan `%s`.
- Kalau ada beberapa bahasa, perbarui semuanya atau sebutkan yang belum.
- Cari test yang memeriksa teks lama, lalu sesuaikan.
- Detail teknis error tetap dicatat di log, jangan ditampilkan ke pengguna.
- Jangan ubah teks hukum (syarat, privasi, persetujuan) tanpa izin. Usulkan saja.

## Cara melapor
Tunjukkan perubahan penting dalam tabel "Sebelum / Sesudah". Beri alasan hanya kalau tidak jelas dengan sendirinya. Laporannya juga harus singkat.

## Referensi
- [Daftar kata](./references/daftar-kata.md): pengganti istilah teknis dan kata klise. Baca saat merapikan teks.
- [Contoh sebelum dan sesudah](./references/contoh.md): landing page, error, halaman kosong, dan lainnya. Baca saat menulis jenis teks tersebut.
