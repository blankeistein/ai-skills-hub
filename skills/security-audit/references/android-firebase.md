# Checklist Android (Kotlin/Compose) dan Firebase

Daftar isi: A. Manifest · B. Penyimpanan data lokal · C. Jaringan · D. Komponen & IPC · E. WebView · F. Kode & build · G. Firebase Auth · H. Firestore/RTDB Rules · I. Cloud Functions · J. Storage · K. App Check & kunci API

## A. AndroidManifest.xml
- `android:debuggable="true"` pada release; `android:allowBackup="true"` yang memungkinkan data aplikasi diambil lewat backup (set false atau definisikan `dataExtractionRules`/`fullBackupContent`).
- `android:usesCleartextTraffic="true"` atau `networkSecurityConfig` yang mengizinkan HTTP / mempercayai user CA di release.
- Komponen `exported="true"` (Activity, Service, Receiver, Provider) tanpa `permission` atau tanpa kebutuhan nyata. Intent-filter otomatis membuat komponen exported (Android 12+ mewajibkan eksplisit).
- Deep link/App Link: parameter dari URI divalidasi; tidak langsung melakukan aksi sensitif (login, transfer, buka WebView) berdasarkan link.
- Permission berlebihan (storage luas, lokasi, kontak) tanpa alasan — penting khususnya untuk aplikasi anak.

## B. Penyimpanan data lokal
- Token, password, kunci enkripsi, data pribadi tidak disimpan plain di `SharedPreferences`, SQLite/Room, file, atau external storage. Gunakan `EncryptedSharedPreferences`/Android Keystore; SQLCipher bila DB perlu dienkripsi.
- Tidak ada `MODE_WORLD_READABLE/WRITEABLE`; file sensitif tidak di `getExternalFilesDir` atau Downloads.
- Clipboard, screenshot, dan recent apps: layar sensitif memakai `FLAG_SECURE`.
- Cache/thumbnail berisi konten pribadi dihapus saat logout.

## C. Jaringan
- HTTPS di mana-mana; tidak ada `TrustManager` yang menerima semua sertifikat, `HostnameVerifier { true }`, atau `onReceivedSslError` → `proceed()`.
- Certificate pinning untuk API sensitif (pertimbangkan risiko rotasi sertifikat).
- Tidak ada API key/secret privat di `BuildConfig`, `strings.xml`, `google-services.json`-adjacent file, atau hard-coded di Kotlin — APK mudah didekompilasi. Anggap semua yang ada di APK publik.
- Log (`Log.d`, Timber, OkHttp `HttpLoggingInterceptor.Level.BODY`) tidak mencetak token/password/pesan pada release.

## D. Komponen, Intent, IPC
- Intent implisit tidak membawa data sensitif; gunakan `PendingIntent` dengan `FLAG_IMMUTABLE`.
- `ContentProvider` exported memvalidasi URI (path traversal, SQL injection di `selection`) dan izin.
- `BroadcastReceiver` mengonfirmasi pengirim; hindari broadcast global berisi data sensitif.
- Input dari Intent extras/deep link dianggap tidak tepercaya.

## E. WebView
- `setJavaScriptEnabled(true)` hanya bila perlu dan hanya memuat konten tepercaya; `addJavascriptInterface` hanya pada konten yang dikendalikan sendiri dan dengan `@JavascriptInterface` minimal.
- `setAllowFileAccess`, `setAllowUniversalAccessFromFileURLs` dimatikan; URL yang dimuat divalidasi (allowlist host).

## F. Kode dan build
- R8/ProGuard aktif untuk release (mempersulit, bukan melindungi). Tidak ada kode debug/backdoor/`BuildConfig.DEBUG`-bypass.
- Enkripsi memakai AES-GCM, bukan ECB/DES; IV acak per pesan; kunci tidak hard-coded; hash password bukan MD5/SHA-1. Untuk fitur chat terenkripsi, periksa: pembangkitan kunci, tempat kunci disimpan, apakah metadata/kunci bocor ke server, dan perilaku saat sinkron antar-perangkat.
- Keystore rilis, `local.properties`, `google-services.json` dengan kunci terbatas tidak ada di repo publik. File `.jks` tidak di-commit.
- Dependensi (Gradle) diperbarui; library tidak resmi/abandoned.
- Validasi input di UI tidak cukup: aturan yang sama harus ada di server/rules.

## G. Firebase Auth
- Provider yang tidak dipakai dinonaktifkan; sign-up anonim hanya bila memang diperlukan (akun anonim mudah dibuat massal).
- Email enumeration protection aktif; verifikasi email diwajibkan jika dipakai sebagai syarat akses.
- **Custom claims/role** diatur dari server (Admin SDK), bukan dari klien atau dokumen yang bisa ditulis user.
- Pemeriksaan `request.auth.token.email_verified` bila relevan.

## H. Firestore / Realtime Database Rules (sumber celah terbesar di app Firebase)
Periksa file `firestore.rules`, `database.rules.json`, dan **rules yang benar-benar ter-deploy** di console (bisa berbeda dari repo).
- Merah: `allow read, write: if true;`, `".read": true`, `".write": true`, aturan "test mode" yang kedaluwarsa atau tak pernah diganti.
- Kuning: `allow read, write: if request.auth != null;` — setiap user login, termasuk akun anonim, dapat membaca/menulis semua data. Harus dibatasi ke `request.auth.uid == resource.data.ownerId` atau keanggotaan.
- Rules per koleksi mencakup `create`, `update`, `delete` terpisah. Pada `update`, batasi **field yang boleh berubah** (`request.resource.data.diff(resource.data).affectedKeys().hasOnly([...])`) supaya user tidak mengubah `role`, `balance`, `isPaid`, `ownerId`.
- Validasi data pada write: tipe, panjang, nilai wajar, `request.resource.data.uid == request.auth.uid`, timestamp dari `request.time` bukan dari klien.
- Subcollection tidak mewarisi aturan induk; periksa `match /{document=**}` yang terlalu luas.
- Query: rules bukan filter. Jika klien dapat `list`/query seluruh koleksi `users`, semua dokumen bisa dibaca; batasi `list` dan jangan simpan data sensitif orang lain di dokumen yang bisa dibaca bersama.
- Realtime Database: `.read` di root atau node tinggi mewariskan ke bawah; `.validate` untuk bentuk data; indeks untuk query agar tidak membuka penuh.
- Data anak/siswa, nomor telepon, alamat, dan pesan chat tidak berada di path yang dapat dibaca user lain.

## I. Cloud Functions / backend
- Callable function memeriksa `context.auth` dan **otorisasi** (bukan hanya login). HTTP function memverifikasi ID token dan/atau signature.
- Input divalidasi; tidak mempercayai `uid`, `role`, `price` dari payload.
- Trigger yang menulis balik ke dokumen tidak menciptakan loop tak terbatas (biaya) dan idempoten.
- Secret disimpan di Secret Manager / `defineSecret`, bukan di kode atau config publik.
- Rate limit / App Check untuk fungsi yang memanggil layanan berbayar (LLM, SMS, email) agar tidak disalahgunakan menjadi tagihan besar (denial of wallet).

## J. Cloud Storage
- `storage.rules` tidak `allow read, write: if true`; path berisi UID dan dicocokkan dengan `request.auth.uid`.
- Batasi `request.resource.size` dan `contentType`.
- URL unduhan dengan token tidak dibagikan luas; file privat memakai signed URL berumur pendek.

## K. App Check dan API key
- API key Firebase di klien memang publik, namun amankan dengan pembatasan (package name + SHA-1, HTTP referrer, daftar API yang diizinkan) dan jangan andalkan kerahasiaannya.
- Aktifkan App Check (Play Integrity untuk Android, reCAPTCHA untuk web) untuk Firestore, RTDB, Storage, Functions, lalu enforce setelah masa uji.
- Kunci service account/Admin SDK **tidak boleh** ada di aplikasi klien atau repo; jika pernah ter-commit, anggap bocor dan rotasi.
