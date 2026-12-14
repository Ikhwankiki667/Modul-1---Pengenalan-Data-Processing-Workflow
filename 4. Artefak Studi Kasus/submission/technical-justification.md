# Technical Justification

## 1. Architecture Decision

**Architecture Decision:**
Satu processing path yang dapat dijalankan ulang — source -> processor -> output -> validator.
Tidak ada pemisahan path (misalnya speed layer + batch layer) karena kasus ini berukuran
lokal, volume kecil, dan requirement hanya menuntut: output benar, rerun aman, dan dapat
dipulihkan setelah failure.

**Idempotency Decision:**
`event_id` digunakan di processor sebagai idempotency key: saat membentuk logical record,
processor melakukan dedup sehingga satu `event_id` hanya menghasilkan satu baris output.
Output ditulis ulang penuh secara atomic (file sementara -> replace), bukan append, sehingga
rerun pada input yang sama selalu menghasilkan state logis yang identik.

**Reason & Trade-off:**
Rerun dilakukan dengan menulis ulang seluruh output (full rewrite, O(n)); ini tidak efisien
untuk dataset sangat besar, tetapi aman dan paling sederhana untuk kasus ini karena tidak
memerlukan state tambahan. Pendekatan append/incremental ditolak karena membutuhkan
penyimpanan state tambahan tanpa kebutuhan yang jelas. Atomic write dipilih agar failure di
tengah penulisan tidak meninggalkan output setengah tertulis (penyebab umum duplicate effect
saat rerun). Validator tetap dijalankan terpisah sebagai quality gate dengan dependency
`service_completed_successfully`.

## 2. Implementation Changes

**File:** `processor/process.py`

**Perubahan:**
1. Output ditulis secara atomic: data ditulis ke file temporary, lalu di-`replace` ke
   `processed.csv`.
2. Directory output dipastikan ada sebelum penulisan.
3. Guard struktur kolom input (fail-fast jika kolom wajib tidak lengkap).

**Alasan:**
Atomic write menjamin tidak ada output setengah tertulis saat failure sehingga rerun selalu
di atas state yang utuh (mendukung AC-04/AC-05); dedup `event_id` yang sudah ada kini aman
dikombinasikan dengan penulisan ulang penuh (AC-02). Guard kolom memperjelas diagnosis
failure pada input yang salah struktur.

## 3. Failure & Recovery

**Failure:**
`FAIL_MODE=1` -> processor exit 1 sebelum output ditulis; validator tidak dijalankan.
(Bonus: input invalid `NOT_A_NUMBER` membuat validator exit 4.)

**Diagnosis:**
Log menunjukkan `PROCESSOR FAILURE: intentional failure requested by FAIL_MODE=1` — failure
terisolasi di tahap processing, dan `service_completed_successfully` menghentikan validator
lebih awal. Output lama tidak berubah/robek karena write bersifat atomic.

**Recovery:**
`FAIL_MODE=0` -> pipeline dijalankan ulang -> `Validation passed: 4 logical records`,
hash output konsisten (lihat `evidence/E03-recovery.png` dan `E02-rerun.png`).

---

*(Referensi evidence: `evidence/E01-success.png`, `evidence/E02-rerun.png`, `evidence/E03-recovery.png`.)*

![E01 — run sukses](evidence/E01-success.png)

![E02 — rerun idempoten](evidence/E02-rerun.png)

![E03 — recovery setelah failure](evidence/E03-recovery.png)
