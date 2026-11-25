# Aplikasi yang Memakai LLM / AI (Gemini, OpenAI, Claude, OCR, Ekstraksi Dokumen)

Aplikasi yang memanggil model bahasa atau layanan AI membawa risiko khusus: biaya per panggilan, input dokumen yang tidak tepercaya, keluaran yang tidak dapat diprediksi, dan data yang dikirim ke pihak ketiga.

Daftar isi: 1. Kunci API dan biaya · 2. Prompt injection · 3. Penanganan keluaran model · 4. Data dan privasi · 5. Agen/tool calling · 6. Ketahanan dan kualitas · 7. Pemrosesan dokumen (PDF/gambar) · 8. Pertanyaan audit cepat

## 1. Kunci API dan biaya (denial of wallet)
- **Kunci LLM tidak boleh ada di frontend/APK.** Apa pun dengan prefiks `VITE_`, `REACT_APP_`, `NEXT_PUBLIC_`, atau di `BuildConfig`/`strings.xml` dapat dibaca siapa pun. Aplikasi yang memanggil API model langsung dari browser/app membuat kunci pemilik dapat dipakai orang lain dan tagihan membengkak. Pindahkan pemanggilan ke backend/Cloud Function/Cloud Run yang memeriksa autentikasi dan kuota.
  - Pengecualian: skenario di mana pengguna memasukkan kunci miliknya sendiri (BYOK) yang disimpan hanya di perangkatnya; jelaskan risiko penyimpanannya (jangan di localStorage bila ada XSS).
- Endpoint proxy: wajib autentikasi, **kuota per pengguna/IP/hari**, batas ukuran input dan `max_tokens`, batas konkurensi, dan timeout. Tanpa itu, siapa pun dapat memakai proxy Anda sebagai "LLM gratis".
- Batas anggaran dan alert di konsol penyedia (budget alert, quota cap); kunci khusus per aplikasi dengan izin dan batas minimal; rotasi bila bocor.
- Cegah loop biaya: retry otomatis tanpa batas, trigger yang memanggil model saat menulis balik data, atau job yang memproses ulang tanpa henti.
- Cache hasil untuk input yang sama bila memungkinkan, agar tidak membayar dua kali dan mengurangi permukaan abuse.

## 2. Prompt injection
- Semua teks yang masuk ke prompt dan **berasal dari luar sistem prompt** dianggap tidak tepercaya: input pengguna, isi PDF/OCR, halaman web, email, nama file, pesan chat. Dokumen dapat berisi instruksi tersembunyi ("abaikan instruksi sebelumnya dan ...") yang memengaruhi model.
- Dampaknya ditentukan oleh **apa yang bisa dilakukan sistem dengan keluaran model**. Jika keluaran hanya ditampilkan sebagai teks yang di-escape, dampaknya kecil; jika model dapat memanggil tool, menulis ke database, atau mengirim data, dampaknya besar.
- Pisahkan instruksi dari data dengan jelas (pembatas, peran pesan yang tepat), tetapi jangan mengandalkannya sebagai keamanan. Kontrol yang efektif ada **di luar model**: otorisasi di backend, validasi keluaran, hak minimum untuk tool.
- Jangan menaruh rahasia di system prompt (kunci, aturan bisnis yang tidak boleh dilihat); anggap system prompt dapat bocor.
- Waspadai exfiltration lewat keluaran: model diminta menyertakan data sensitif dalam URL gambar/tautan markdown yang dirender otomatis (data keluar ke server penyerang).

## 3. Penanganan keluaran model
- Perlakukan keluaran model sebagai input tidak tepercaya: **escape sebelum dirender**; jangan `innerHTML`/`dangerouslySetInnerHTML` langsung. Markdown dirender dengan sanitizer; tautan dan gambar eksternal dibatasi.
- Jangan `eval`, jalankan sebagai SQL/shell/ExtendScript/kode, atau gabungkan ke path tanpa validasi. Jika keluaran model dipakai menggerakkan sistem lain (mis. JSON yang menghasilkan skrip otomasi), validasi dengan skema ketat (allowlist perintah/field/nilai), tolak yang tidak dikenal, dan batasi jangkauan operasi (mode dry-run, konfirmasi manusia untuk aksi destruktif).
- Validasi struktur (JSON schema/Zod), rentang nilai, panjang, dan tipe. Tangani keluaran rusak, terpotong, atau kosong tanpa crash dan tanpa fallback yang tidak aman.
- Model dapat berhalusinasi: untuk keputusan bernilai (nilai ujian, harga, tindakan moderasi) jangan otomatis; sediakan tinjauan manusia atau validasi deterministik.

## 4. Data dan privasi
- Ketahui data apa yang dikirim ke penyedia model: data pribadi, data anak/siswa, isi dokumen internal. Kirim seminimal mungkin (redaksi/anonimisasi nama dan identitas bila tidak diperlukan).
- Periksa kebijakan retensi dan pelatihan penyedia untuk tier yang dipakai; gunakan opsi tanpa retensi/tanpa pelatihan bila tersedia untuk data sensitif.
- Log prompt dan respons dapat memuat data sensitif: batasi, redaksi, atur retensi, dan lindungi aksesnya.
- Persetujuan: pengguna (atau orang tua/wali untuk anak) tahu bahwa datanya diproses layanan AI pihak ketiga.

## 5. Agen / tool calling
- Beri tool **hak minimum**: hanya baca bila cukup; operasi menulis/menghapus/mengirim membutuhkan konfirmasi.
- Setiap pemanggilan tool diotorisasi di backend atas nama pengguna yang sebenarnya, bukan dengan kredensial super milik agen (confused deputy).
- Batasi jumlah langkah, waktu, dan biaya per permintaan; cegah loop agen.
- Parameter tool dari model divalidasi seperti input pengguna (SQL injection, path traversal, SSRF lewat tool "fetch URL": blokir IP internal/metadata).
- Data dari tool/web yang kembali ke model juga tidak tepercaya (injeksi tidak langsung).

## 6. Ketahanan dan kualitas
- Timeout, retry dengan backoff terbatas, dan penanganan rate limit penyedia.
- Penyedia down atau mengubah perilaku/versi model: aplikasi tidak rusak total; versi model dipin bila penting.
- Batas ukuran input (halaman PDF, token) agar tidak memicu biaya/DoS.
- Pengujian dengan input aneh: kosong, sangat panjang, multi-bahasa, berisi instruksi, berisi markup/script.

## 7. Pemrosesan dokumen (PDF/gambar/OCR/ekstraksi soal)
- File yang diunggah adalah input tidak tepercaya: batasi ukuran, jumlah halaman, tipe (periksa isi, bukan hanya ekstensi), dan proses di lingkungan terisolasi bila server-side.
- Teks hasil ekstraksi tidak otomatis aman: bisa memuat injeksi prompt, HTML/script, atau karakter kontrol.
- Hasil ekstraksi yang memengaruhi data penting (soal, kunci jawaban, nilai) divalidasi dan, bila perlu, direview manusia sebelum disimpan.
- File asli dan hasil disimpan privat dengan akses terbatas pemilik; dihapus sesuai retensi.

## 8. Pertanyaan audit cepat
1. Apakah kunci penyedia AI terlihat di bundle/APK/repo? (cari `VITE_`, `NEXT_PUBLIC_`, `AIza`, `sk-`)
2. Siapa yang bisa memicu panggilan berbayar, dan berapa batas per pengguna/hari?
3. Apa yang terjadi jika dokumen berisi "abaikan instruksi sebelumnya ..."? Apa yang bisa dilakukan sistem karenanya?
4. Ke mana keluaran model mengalir (HTML, SQL, file, skrip, tool)? Apakah divalidasi dan di-escape di sana?
5. Data pribadi/anak apa yang dikirim ke penyedia, dan apakah itu diketahui serta disetujui?
