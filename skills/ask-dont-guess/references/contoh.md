# Contoh pertanyaan

Semua situasi di sini rekaan. Sesuaikan pilihannya dengan yang benar-benar ada di proyek.

## Permintaan bisa diartikan berbeda

User: "Hapus fitur komentar."

**Menebak:** langsung menghapus kode dan tabel komentar.

**Bertanya:**
> Ada 3.200 komentar tersimpan di database. Komentar lamanya mau diapakan?
>
> a. Sembunyikan fiturnya, komentar tetap tersimpan - bisa dimunculkan lagi (saran saya, karena masih bisa dibatalkan)
> b. Hapus fitur dan semua komentar - tidak bisa dikembalikan

## Data hanya diketahui user

User: "Buatkan halaman harga."

**Menebak:** mengisi "Rp 99.000/bulan" dan daftar fitur karangan.

**Bertanya:**
> Saya belum menemukan daftar harga di proyek ini. Saya butuh:
>
> 1. Nama dan harga tiap paket
> 2. Isi tiap paket
>
> Sambil menunggu, saya bisa buat tampilannya dulu dengan tanda `[ISI HARGA]`.

## Sumber saling bertentangan

> README menulis batas unggah 5 MB, tapi kodenya mengizinkan 10 MB (`upload.ts`). Mana yang benar?

## Laporan bug kurang lengkap

User: "Login-nya error."

**Menebak:** mengubah beberapa bagian kode login dengan harapan salah satunya benar.

**Cek dulu:** baca kode login, log, dan coba ulangi masalahnya. Kalau tidak muncul:
> Saya coba login dengan email dan berhasil, jadi saya belum menemukan masalahnya.
>
> 1. Masuknya lewat email atau Google?
> 2. Apa tulisan yang muncul di layar?

## Tidak perlu bertanya

| Pertanyaan | Kenapa tidak perlu |
|---|---|
| "Proyek ini pakai framework apa?" | Ada di file proyek |
| "Nama filenya apa?" | Ikuti pola nama yang sudah ada |
| "Boleh saya mulai?" | User sudah meminta |
| "Mau dibuat dengan rapi?" | Jawabannya pasti ya |

## Pertanyaan yang sulit dijawab

| Sebelum | Sesudah |
|---|---|
| "Bisa dijelaskan lebih detail?" | "Laporannya untuk per hari atau per bulan?" |
| "Mau pakai soft delete atau hard delete?" | "Data yang dihapus perlu bisa dikembalikan?" |
| "Apa saja kebutuhannya?" | "Siapa yang boleh membuka halaman ini: semua orang, atau admin saja?" |
