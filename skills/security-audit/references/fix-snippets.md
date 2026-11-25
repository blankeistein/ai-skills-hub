# Snippet Perbaikan Siap Adaptasi

Pola perbaikan untuk temuan yang paling sering muncul. **Sesuaikan** dengan struktur, nama, dan versi di projek; jangan menempel mentah. Verifikasi di staging/emulator sebelum production.

Daftar isi: 1. Laravel · 2. Webhook pembayaran · 3. Firestore/Storage rules · 4. Cloud Functions · 5. Android · 6. Frontend · 7. Server (Nginx/.htaccess) · 8. Secret yang bocor · 9. Menguji rules

## 1. Laravel

**IDOR: batasi query ke milik user, atau pakai Policy**
```php
// Sebelum: Order::findOrFail($id)  → siapa pun bisa membuka order orang lain
$order = $request->user()->orders()->findOrFail($id);   // 404 bila bukan miliknya

// Atau dengan Policy
// app/Policies/OrderPolicy.php
public function view(User $user, Order $order): bool { return $order->user_id === $user->id; }
// controller
$this->authorize('view', $order);
```

**Mass assignment**
```php
// Model: whitelist field
protected $fillable = ['name', 'email'];     // bukan $guarded = []
// Controller: pakai data tervalidasi saja
$user->update($request->validated());        // bukan $request->all()
```

**Saldo atomik (cegah double spend)**
```php
DB::transaction(function () use ($userId, $amount) {
    $affected = DB::table('wallets')
        ->where('user_id', $userId)
        ->where('balance', '>=', $amount)
        ->decrement('balance', $amount);
    if ($affected === 0) { throw new \DomainException('Saldo tidak cukup'); }
    // catat ledger di transaksi yang sama
});
```

**Rate limit login**
```php
Route::post('/login', [AuthController::class, 'login'])->middleware('throttle:5,1');
// atau RateLimiter::for('login', fn (Request $r) => Limit::perMinute(5)->by($r->input('email').'|'.$r->ip()));
```

**Upload aman**
```php
$request->validate(['file' => ['required', 'file', 'max:5120', 'mimes:pdf,png,jpg,jpeg']]);
$path = $request->file('file')->store('uploads');          // nama acak, disk privat ('local'), bukan public
// unduh lewat controller yang memeriksa pemilik: return Storage::download($path);
```

**SQL: gunakan binding**
```php
DB::select('SELECT * FROM users WHERE email = ?', [$email]);
$q->orderBy(in_array($col, ['name', 'created_at'], true) ? $col : 'created_at');   // nama kolom: allowlist
```

**Produksi:** `APP_DEBUG=false`, `APP_ENV=production`, `php artisan config:cache`, document root ke `public/`.

## 2. Webhook pembayaran

**Pola umum (HMAC atas body mentah, perbandingan waktu-konstan)**
```php
$raw = $request->getContent();
$expected = hash_hmac('sha256', $raw, config('services.gateway.private_key'));
if (! hash_equals($expected, (string) $request->header('X-Callback-Signature'))) {
    abort(403);
}
```

**Midtrans (signature_key)**
```php
$expected = hash('sha512', $orderId . $statusCode . $grossAmount . config('services.midtrans.server_key'));
if (! hash_equals($expected, (string) $request->input('signature_key'))) { abort(403); }
```

**Pemenuhan idempotent dan cocokkan nominal**
```php
DB::transaction(function () use ($payload) {
    $order = Order::where('code', $payload['order_id'])->lockForUpdate()->firstOrFail();
    if ($order->status === 'paid') { return; }                          // callback ulang diabaikan
    if ((int) $payload['gross_amount'] !== (int) $order->total) { abort(422); }   // nominal harus cocok
    if (in_array($payload['transaction_status'], ['settlement', 'capture'], true)) {
        $order->update(['status' => 'paid', 'paid_at' => now()]);
        // kirim akses produk satu kali
    }
});
```

## 3. Firestore / Storage rules

**Pola dasar: pemilik saja, dan batasi field yang boleh diubah**
```
rules_version = '2';
service cloud.firestore {
  match /databases/{database}/documents {
    function signedIn() { return request.auth != null; }
    function isOwner(uid) { return signedIn() && request.auth.uid == uid; }
    function isTeacher() { return signedIn() && request.auth.token.role == 'teacher'; }  // claim di-set via Admin SDK

    match /users/{uid} {
      allow read: if isOwner(uid);
      allow create: if isOwner(uid)
        && request.resource.data.keys().hasOnly(['displayName', 'photoUrl', 'createdAt'])
        && request.resource.data.createdAt == request.time;
      allow update: if isOwner(uid)
        && request.resource.data.diff(resource.data).affectedKeys().hasOnly(['displayName', 'photoUrl']);
      allow delete: if false;
    }
  }
}
```

**Chat: hanya anggota, pengirim tidak bisa dipalsukan, pesan tidak bisa diubah**
```
match /conversations/{cid} {
  allow read: if signedIn() && request.auth.uid in resource.data.members;
  allow write: if false;                       // dibuat/diubah lewat Cloud Function (Admin SDK)

  match /messages/{mid} {
    function isMember() {
      return signedIn() &&
        request.auth.uid in get(/databases/$(database)/documents/conversations/$(cid)).data.members;
    }
    allow read: if isMember();
    allow create: if isMember()
      && request.resource.data.senderId == request.auth.uid
      && request.resource.data.createdAt == request.time
      && request.resource.data.keys().hasOnly(['senderId', 'ciphertext', 'iv', 'createdAt'])
      && request.resource.data.ciphertext.size() < 20000;
    allow update, delete: if false;
  }
}
```

**Penutup default** (tambahkan di akhir; semua yang tidak diatur eksplisit ditolak)
```
match /{document=**} { allow read, write: if false; }
```
Catatan: aturan bersifat OR antar `match` yang cocok; pastikan tidak ada `match` lain yang membuka kembali.

**Storage rules**
```
rules_version = '2';
service firebase.storage {
  match /b/{bucket}/o {
    match /users/{uid}/{allPaths=**} {
      allow read: if request.auth != null && request.auth.uid == uid;
      allow write: if request.auth != null && request.auth.uid == uid
        && request.resource.size < 5 * 1024 * 1024
        && request.resource.contentType.matches('image/.*');
    }
  }
}
```

## 4. Cloud Functions (v2, callable)
```ts
import { onCall, HttpsError } from "firebase-functions/v2/https";
import { defineSecret } from "firebase-functions/params";
const GEMINI_KEY = defineSecret("GEMINI_KEY");               // simpan di Secret Manager, bukan di kode/bundle

export const extractQuestions = onCall(
  { enforceAppCheck: true, secrets: [GEMINI_KEY], maxInstances: 5, timeoutSeconds: 120 },
  async (req) => {
    if (!req.auth) throw new HttpsError("unauthenticated", "Login diperlukan");
    // 1) otorisasi: apakah req.auth.uid berhak memakai fitur ini?
    // 2) kuota: transaksi Firestore pada dokumen kuota per-uid per-hari; tolak bila habis
    // 3) validasi ukuran/tipe input dari req.data
    // 4) panggil model dengan kunci server, validasi keluaran dengan skema sebelum dikembalikan
  }
);
```

## 5. Android

**Larang cleartext dan backup, tentukan trust anchor**
```xml
<!-- AndroidManifest.xml -->
<application
    android:allowBackup="false"
    android:usesCleartextTraffic="false"
    android:networkSecurityConfig="@xml/network_security_config" ... >

<!-- res/xml/network_security_config.xml -->
<network-security-config>
  <base-config cleartextTrafficPermitted="false">
    <trust-anchors><certificates src="system"/></trust-anchors>
  </base-config>
</network-security-config>
```

**Komponen tidak perlu exported**
```xml
<activity android:name=".InternalActivity" android:exported="false" />
```

**Penyimpanan token/kunci:** gunakan Android Keystore (kunci non-exportable) untuk mengenkripsi data sensitif; `EncryptedSharedPreferences`/Jetpack Security Crypto banyak dipakai, tetapi cek status terbarunya karena library tersebut sudah ditandai tidak dikembangkan lagi; alternatifnya Tink + DataStore.

**AES-GCM dengan IV acak per pesan**
```kotlin
val cipher = Cipher.getInstance("AES/GCM/NoPadding")
cipher.init(Cipher.ENCRYPT_MODE, key)                 // IV 12 byte dibangkitkan acak oleh provider
val iv = cipher.iv
cipher.updateAAD(conversationId.toByteArray())        // ikat ke konteks
val ciphertext = cipher.doFinal(plaintext)
// simpan iv + ciphertext; JANGAN memakai ulang IV dengan kunci yang sama
```

**Hilangkan log sensitif pada release:** pakai `if (BuildConfig.DEBUG)` atau Timber tree yang tidak mencatat di release; R8 aktif (`isMinifyEnabled = true`).

**Layar sensitif:** `window.setFlags(FLAG_SECURE, FLAG_SECURE)`.

## 6. Frontend
```tsx
// Render HTML dari sumber tidak tepercaya: sanitasi dulu
import DOMPurify from "dompurify";
<div dangerouslySetInnerHTML={{ __html: DOMPurify.sanitize(html) }} />

// Rahasia: jangan di bundle. Panggil backend yang memegang kunci.
const res = await fetch("/api/extract", { method: "POST", headers: { Authorization: `Bearer ${idToken}` }, body });

// Tautan dari pengguna: validasi skema
const safe = /^https?:\/\//i.test(url) ? url : "#";
```
Content-Security-Policy minimal yang dapat dikencangkan bertahap: `default-src 'self'; img-src 'self' data:; script-src 'self'; object-src 'none'; base-uri 'self'; frame-ancestors 'self'`.

## 7. Server

**Nginx**
```nginx
server_tokens off;
add_header X-Content-Type-Options "nosniff" always;
add_header X-Frame-Options "SAMEORIGIN" always;
add_header Referrer-Policy "strict-origin-when-cross-origin" always;
add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;
location ~ /\.(?!well-known) { deny all; }                     # .env, .git, dll.
location ~* \.(sql|bak|log|zip|tar\.gz)$ { deny all; }
```

**.htaccess (cPanel/Apache)**
```apache
Options -Indexes
<FilesMatch "^\.(env|git|htpasswd)">
  Require all denied
</FilesMatch>
# folder uploads/.htaccess: cegah eksekusi skrip
<FilesMatch "\.(php|phtml|phar)$">
  Require all denied
</FilesMatch>
```

**Cloud Run:** jalankan sebagai non-root (`USER node`/`USER app`), secret dari Secret Manager, service account dengan hak minimum, `--max-instances` dan `--concurrency` untuk membatasi biaya.

## 8. Secret yang bocor (urutan penting)
1. **Cabut/rotasi** kunci di penyedia (buat yang baru, matikan yang lama). Ini langkah yang benar-benar menutup risiko.
2. Periksa log penggunaan penyedia untuk aktivitas tidak wajar sejak kunci bocor.
3. Pindahkan secret ke env/Secret Manager; tambahkan ke `.gitignore`; perbarui `.env.example` dengan placeholder.
4. Bersihkan riwayat Git bila repo publik/dibagikan (`git filter-repo --path .env --invert-paths`, atau BFG), lalu force-push dan minta kolaborator meng-clone ulang. Tanpa langkah 1, ini tidak berguna.
5. Batasi kunci baru (API restrictions, package/referrer, kuota).

## 9. Menguji rules (Firebase Emulator)
```js
import { initializeTestEnvironment, assertFails, assertSucceeds } from "@firebase/rules-unit-testing";
import { readFileSync } from "node:fs";

const env = await initializeTestEnvironment({
  projectId: "demo-test",
  firestore: { rules: readFileSync("firestore.rules", "utf8") },
});
const alice = env.authenticatedContext("alice").firestore();
const bob = env.authenticatedContext("bob").firestore();
const anon = env.unauthenticatedContext().firestore();

await assertSucceeds(alice.doc("users/alice").get());   // pemilik boleh
await assertFails(bob.doc("users/alice").get());        // user lain tidak boleh
await assertFails(anon.doc("users/alice").get());       // anonim tidak boleh
await assertFails(alice.doc("users/alice").update({ role: "admin" }));  // eskalasi ditolak
```
