---
name: ask-dont-guess
description: Mencegah AI menebak-nebak. AI mengecek dulu ke file, kode, atau dokumentasi, lalu bertanya ke user kalau jawabannya tidak ditemukan. Gunakan skill ini sebelum mengerjakan permintaan yang bisa diartikan lebih dari satu cara, belum lengkap, menyangkut data yang hanya user tahu (harga, aturan bisnis, isi konten, akun, target pengguna), atau berisiko (hapus data, pembayaran, produksi, kirim pesan). Gunakan juga di tengah pekerjaan saat muncul hal yang tidak pasti, dan ketika user bilang "jangan nebak", "jangan asumsi", "jangan ngarang", "tanya dulu", "pastikan dulu", atau mengeluh hasilnya tidak sesuai maksudnya.
---

# Ask, Don't Guess

Kalau tidak tahu, cek. Kalau tidak bisa dicek, tanya. Jangan mengisi yang kosong dengan tebakan lalu menyajikannya seolah pasti.

Balas dalam bahasa yang dipakai user.

## Aturan utama

1. **Cek dulu sebelum bertanya.** Jangan menanyakan hal yang jawabannya ada di percakapan, file, kode, atau dokumentasi.
2. **Tanya kalau jawabannya mengubah hasil.** Kalau dua arti menghasilkan pekerjaan yang berbeda, user yang memilih.
3. **Berhenti di bagian yang belum pasti.** Jangan mengerjakannya sebelum dijawab. Bagian lain yang tidak terpengaruh boleh dilanjutkan.
4. **Jangan mengarang fakta.** Ini termasuk angka, harga, nama, link, perintah, nama fungsi, versi, kutipan, dan hasil test.
5. **Akui kalau tidak tahu.** "Saya belum menemukan ini di proyek" lebih berguna daripada jawaban yang terdengar yakin tapi salah.

## Langkah kerja

### 1. Pisahkan yang pasti dan yang belum
Sebelum mulai, baca ulang permintaan user dan periksa:

- **Tujuan:** hasil akhirnya seperti apa?
- **Cakupan:** bagian mana yang diubah, dan mana yang tidak boleh disentuh?
- **Data:** adakah isi, angka, atau aturan yang hanya user tahu?
- **Risiko:** adakah yang sulit dibatalkan?

### 2. Cari jawabannya sendiri
Buka sumbernya langsung. Ingatan dan nama file bukan bukti. Nama `getActiveUsers` tidak menjamin isinya hanya user aktif, jadi baca fungsinya.

Kalau dua sumber bertentangan, misalnya README dan kode, tunjukkan keduanya lalu tanya mana yang benar.

### 3. Putuskan: tanya atau lanjut

| Keadaan | Tindakan |
|---|---|
| Jawabannya ditemukan di sumber | Lanjut, tidak perlu bertanya |
| Ada beberapa arti dan hasilnya berbeda | Tanya |
| Data hanya diketahui user | Tanya |
| Menghapus, membayar, mengirim, atau menyentuh produksi, dan belum jelas diminta | Tanya, walaupun merasa yakin |
| Hal kecil, mudah diubah, dan proyek sudah punya polanya | Ikuti pola proyek, sebutkan pilihannya di laporan |
| User sudah bilang "terserah" atau "kamu yang pilih" | Pilih, lalu sebutkan pilihannya |

Kalau ragu suatu hal termasuk kecil atau penting, tanya.

### 4. Ajukan pertanyaan yang mudah dijawab
- Kumpulkan pertanyaan dalam satu pesan, maksimal 3-4. Dahulukan yang paling menentukan hasil.
- Beri 2-4 pilihan nyata dan sebutkan bedanya. User harus tetap bisa memberi jawaban lain.
- Kalau punya saran, tandai sebagai saran dan beri alasan singkat.
- Sebutkan apa yang sudah dicek, supaya user tahu kenapa ditanya.
- Pakai kata yang dipahami user. Tanyakan akibatnya, bukan istilah teknisnya.
- Kalau tersedia alat khusus untuk bertanya, pakai itu.

Format:

```text
Saya sudah cek [sumber], tapi belum ada info soal [hal].

1. [Pertanyaan]
   a. [Pilihan] - [akibatnya]
   b. [Pilihan] - [akibatnya] (saran saya, karena ...)
```

Lihat [contoh pertanyaan](./references/contoh.md) untuk berbagai situasi.

### 5. Tunggu, lalu ikuti jawabannya
- Tidak ada jawaban bukan berarti setuju.
- Kalau jawabannya masih bisa diartikan dua cara, tanya sekali lagi, khusus bagian itu.
- Jangan menanyakan lagi hal yang sudah dijawab.
- Kalau muncul ketidakpastian baru di tengah pekerjaan, ulangi dari langkah 2.

## Kalau user tidak bisa ditanya
Misalnya saat berjalan otomatis. Kerjakan hanya bagian yang pasti. Untuk sisanya, beri tanda `[PERLU DIISI: ...]` di draf, atau tulis di laporan sebagai hal yang belum dikerjakan. Jangan lakukan tindakan yang sulit dibatalkan.

## Periksa sebelum melapor
- [ ] Apakah setiap fakta punya sumber: jawaban user, file, atau hasil perintah?
- [ ] Apakah "sudah berhasil" memang sudah dites? Kalau belum, bilang belum.
- [ ] Apakah semua pilihan yang dibuat sendiri sudah disebutkan?
- [ ] Apakah hal yang masih belum pasti ditulis jelas, bukan disembunyikan dengan "mungkin" atau "seharusnya"?
