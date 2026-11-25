# Threat Modeling Ringkas

Gunakan untuk audit menyeluruh atau projek dengan data sensitif. Tujuannya mengarahkan review ke tempat yang paling mungkin diserang, bukan membuat dokumen panjang. Cukup 10–15 menit dan hasilnya satu tabel kecil di bagian "Ringkasan" laporan.

Daftar isi: 1. Empat pertanyaan · 2. Aset · 3. Aktor penyerang · 4. STRIDE per komponen · 5. Pola penyalahgunaan (abuse case) · 6. Rantai serangan · 7. Keluaran

## 1. Empat pertanyaan
1. Apa yang kita lindungi? (aset)
2. Siapa yang mungkin menyerang, dan apa motivasinya? (aktor)
3. Lewat mana mereka masuk? (permukaan serangan: endpoint, rules, intent, webhook, upload, panel admin, pihak ketiga)
4. Apa yang terjadi kalau berhasil, dan apa yang sudah menahannya? (dampak dan kontrol)

## 2. Aset (tanyakan: kalau ini bocor/rusak, siapa yang rugi?)
- Data pribadi: nama, email, telepon, alamat, foto, lokasi; **data anak/siswa** (nilai, kelas, identitas) dan pesan pribadi.
- Kredensial dan kunci: password hash, token, API key, service account, kunci enkripsi, keystore rilis.
- Uang dan hak akses: saldo, voucher, produk digital berbayar, status langganan, kuota LLM/OCR/SMS.
- Integritas: skor ujian, status pesanan, role admin, isi konten yang dipercaya orang.
- Ketersediaan dan biaya: layanan tetap hidup; tagihan cloud tidak meledak.
- Reputasi dan hukum: kebocoran data pribadi (terutama anak) berkonsekuensi hukum dan kepercayaan.

## 3. Aktor penyerang (pilih yang relevan)
| Aktor | Kemampuan tipikal | Yang biasanya dicoba |
|---|---|---|
| Pengunjung anonim/bot | Otomatis, massal | Scan `.env`, `.git`, `phpinfo`, brute force login, spam form, enumerasi ID, mengisi Firebase terbuka |
| Pengguna biasa jahat | Punya akun sah | IDOR, mengubah harga/role, memakai fitur berbayar tanpa bayar, mengintip data orang lain |
| Pengguna iseng/anak | Rasa ingin tahu, alat dasar | Mengubah request, DevTools, mengedit APK, melewati batas waktu ujian |
| Penyerang terarah | Waktu dan target jelas | Phishing admin, XSS tersimpan ke admin, supply chain, menebak kunci |
| Orang dalam/mantan kolaborator | Punya akses lama | Akun/kunci yang tidak dicabut, akses repo/hosting lama |
| Pihak ketiga | Menerima data/integrasi | Webhook palsu, kebocoran di layanan pihak ketiga, dependensi berbahaya |
| Peneliti/rival | Membaca bundle/APK | Mengambil key dari frontend/APK, scraping konten berbayar |

## 4. STRIDE per komponen
Untuk setiap komponen utama (klien, API/backend, database/rules, storage file, integrasi pihak ketiga, panel admin), tanyakan satu per satu:

- **S**poofing — bisakah seseorang berpura-pura menjadi user/admin/server? (token lemah, webhook tanpa signature, deep link)
- **T**ampering — bisakah data diubah tanpa izin? (mass assignment, rules update longgar, parameter harga)
- **R**epudiation — jika terjadi penyalahgunaan, adakah jejak? (log aksi admin, riwayat perubahan saldo/status)
- **I**nformation disclosure — bisakah data bocor? (IDOR, response berlebih, log, backup, key di bundle)
- **D**enial of service — bisakah layanan/biaya dihabiskan? (tanpa rate limit, upload besar, pemanggilan LLM berulang)
- **E**levation of privilege — bisakah user biasa menjadi admin/pemilik? (role di dokumen yang dapat ditulis user, claims dari klien)

## 5. Pola penyalahgunaan (abuse case)
Tulis sebagai kalimat "sebagai X, saya ingin Y, dengan cara Z". Contoh:
- Sebagai pembeli, saya ingin mengunduh produk digital tanpa membayar, dengan memanggil endpoint unduh langsung / memalsukan webhook "paid".
- Sebagai siswa, saya ingin melihat nilai teman, dengan mengganti `student_id` di request.
- Sebagai orang asing, saya ingin mengirim pesan ke anak, dengan mencari username atau memanfaatkan koleksi pengguna yang dapat di-list.
- Sebagai anonim, saya ingin menghabiskan kuota LLM pemilik, dengan memanggil fungsi/endpoint ekstraksi berulang.
- Sebagai admin yang akunnya diambil alih, saya ingin mengekspor semua data — adakah batas, notifikasi, atau audit?

## 6. Rantai serangan
Cari kombinasi temuan yang saling menguatkan, lalu naikkan prioritasnya:
- Stored XSS di nama pengguna + token di `localStorage` + admin membuka daftar user → pengambilalihan admin.
- User enumeration + tanpa rate limit + password lemah → pengambilalihan akun massal.
- Koleksi `users` dapat di-list + ID berurutan + IDOR → pengambilan seluruh data.
- Key LLM di bundle + tanpa kuota → tagihan besar dalam semalam.
- File upload tanpa validasi + folder upload mengeksekusi PHP → eksekusi kode.

## 7. Keluaran
Satu tabel singkat di laporan:

| Aset | Aktor utama | Titik masuk | Kontrol saat ini | Celah | Prioritas |
|---|---|---|---|---|---|

Gunakan tabel ini untuk memilih area yang dibaca paling dalam.
