# Experiment Report — Modul 1

![E01 — environment siap](evidence/E01-environment.png)

## 1. Architecture Decision

### CAP
- Scenario: Workflow berjalan lokal (single node) di Docker Compose. Tidak ada
  replikasi data maupun partisi jaringan antar node pada level sistem ini.
- Decision: Untuk kebutuhan praktikum ini, trade-off CAP lebih diposisikan
  sebagai **latihan penalaran arsitektur**, bukan klaim tentang Docker Compose.
  Sistem dirancang mengutamakan **Consistency** dan **Partition Tolerance** (CP):
  output hanya ditulis setelah seluruh input selesai diproses secara
  deterministik, sehingga hasil yang dibaca validator konsisten dengan input.
- Trade-off: Karena mengutamakan konsistensi, ketersediaan (Availability) saat
  terjadi kegagalan menjadi terbatas — ketika processor gagal, pipeline berhenti
  dan validator tidak dijalankan sama sekali, bukan melanjutkan dengan data
  parsial.
- Recovery/reconciliation implication: Kegagalan ditangani dengan menghentikan
  pipeline (fail-fast) lalu menjalankan ulang setelah penyebab diperbaiki.
  Karena output ditulis secara atomik dan idempoten, rerun menghasilkan output
  logis yang sama sehingga tidak diperlukan rekonsiliasi manual.

### Lambda vs Kappa
- Decision: Desain ini lebih dekat ke pola **Kappa** (satu jalur pemrosesan),
  disederhanakan untuk data batch lokal: satu jalur tunggal
  input → processor → output → validator.
- Workload rationale: Beban kerja praktikum kecil, deterministik, dan
  berbasis file (CSV). Tidak ada kebutuhan jalur cepat (speed layer) terpisah
  dari jalur batch, sehingga dua jalur seperti pada Lambda hanya menambah
  kompleksitas tanpa manfaat.
- Reprocessing rationale: Karena pemrosesan idempoten dan output ditulis ulang
  dari nol (full rewrite) dari input, reprocessing sama dengan menjalankan
  pipeline dari awal — sesuai filosofi Kappa di mana pemrosesan ulang
  menggunakan logika yang sama.
- Operational trade-off: Jalur tunggal lebih sederhana dioperasikan dan
  di-debug, tetapi kurang fleksibel untuk kebutuhan latensi rendah / real-time.
  Lambda lebih fleksibel namun lebih kompleks karena harus menjaga konsistensi
  dua jalur (batch + speed).

## 2. Workflow Design

- Input: `data/input.csv` (dan `data/input-duplicate.csv` untuk pengujian
  duplikat), di-mount read-only ke container pada `/data`.
- Processor: `processor/process.py` — membaca CSV, memvalidasi kolom wajib
  (`event_id`, `customer`, `amount`), melakukan deduplikasi berdasarkan
  `event_id`, mengurutkan hasil secara deterministik, lalu menulis ke
  `/output/processed.csv` melalui temporary file dan atomic replace.
- Validator: `validator/validate.py` — memverifikasi tidak ada `event_id`
  duplikat, himpunan `event_id` tepat `{1001, 1002, 1003}`, dan seluruh status
  bernilai `processed`.
- Output: `output/processed.csv` dengan kolom
  `event_id, customer, amount, status`.
- Dependency: `validator` bergantung pada `processor` melalui
  `depends_on: condition: service_completed_successfully` — validator hanya
  berjalan bila processor selesai dengan exit code 0.
- Failure boundary: Batas kegagalan berada di akhir tahap processor. Jika
  processor gagal, tidak ada output valid yang dihasilkan dan validator tidak
  dijalankan, sehingga data parsial tidak pernah dianggap sah.

![E03 — diagram workflow](evidence/E03-workflow.png)

## 3. Idempotency Design

- Idempotency key: `event_id`. Setiap event diidentifikasi secara unik oleh
  `event_id`.
- Duplicate detection: Processor menyimpan `event_id` yang sudah dilihat dalam
  sebuah himpunan (`unique`); baris dengan `event_id` yang sudah ada dilewati.
  `event_id` kosong ditolak sebagai error.
- Retry scenario: Jika pipeline dijalankan ulang (retry) dengan input logis yang
  sama, hasilnya identik. Pengujian: `input-duplicate.csv` berisi 4 baris dengan
  `event_id 1001` muncul dua kali, namun output tetap 3 logical record.
- State/output strategy: Output ditulis deterministik (diurutkan berdasarkan
  `event_id`) ke temporary file lalu di-replace secara atomik ke
  `processed.csv`. Dengan begitu, file output selalu berupa hasil lengkap, tidak
  pernah setengah jadi, dan rerun menghasilkan byte/hasil logis yang sama.
- Boundary/limitations: Idempotensi bersifat **logis**, bukan transaksional.
  Deduplikasi bergantung pada `event_id`; jika field ini tidak dipercaya
  (mis. id berubah antar pengiriman) duplikasi bisa lolos. Skala besar dengan
  input sangat besar juga menahan seluruh himpunan `event_id` di memori.

![E04 — deduplikasi dan rerun hash identik](evidence/E04-idempotency.png)

## 4. Experiment Result

### Normal Run
- Command: `docker compose up --abort-on-container-failure`
- Result: Processor memproses `input.csv` → `Unique records: 3`; validator
  melaporkan `Validation passed` dan `Validated logical records: 3`. Kedua
  container keluar dengan exit code 0.
- Evidence: screenshot log run normal; `evidence/05-workflow-log.txt`.

![E02 — run normal, validation passed](evidence/E02-successful-run.png)

### Failure Injection
- Failure: Set `FAIL_MODE: "1"` pada `compose.yaml` lalu jalankan ulang.
- Symptom: Processor menampilkan
  `RuntimeError: Intentional failure injection: FAIL_MODE=1` pada
  `process.py:13` dan keluar dengan exit code 1. Container validator tidak
  dijalankan.
- Root cause: Nilai `FAIL_MODE=1` memicu `raise RuntimeError(...)` secara
  sengaja pada tahap awal pemrosesan, sebelum output ditulis.
- Evidence: screenshot log failure injection.

![E05 — processor gagal, validator tidak jalan](evidence/E05-failure.png)

### Fix
- Change: Mengembalikan `FAIL_MODE: "0"` pada `compose.yaml` (bukan mengubah
  logika pemrosesan, karena kegagalan memang disengaja untuk pengujian).
- Evidence: perubahan file `compose.yaml`.

### Verification
- Result: Menjalankan kembali pipeline menghasilkan `Validation passed` dan
  `Validated logical records: 3`, exit code 0 — pipeline kembali normal.
- Proof: screenshot log recovery; `evidence/05-workflow-log.txt`.

![E06 — recovery, validation passed kembali](evidence/E06-recovery.png)

## 5. Technical Reflection

1. What failed? Processor gagal dengan `RuntimeError` saat `FAIL_MODE=1`,
   sehingga seluruh pipeline berhenti dan validator tidak berjalan.
2. Why did it fail? Kegagalan disuntikkan secara sengaja (`raise RuntimeError`)
   untuk menguji perilaku sistem terhadap kegagalan pada tahap pemrosesan.
3. What dependency was affected? Ketergantungan `validator` terhadap
   `processor` (`service_completed_successfully`) membuat validator tidak
   dijalankan ketika processor gagal.
4. Why did the fix work? Karena sumber kegagalan hanyalah flag `FAIL_MODE`,
   mengembalikannya ke `"0"` mematikan injeksi kegagalan tanpa mengubah logika,
   dan karena pemrosesan idempoten, rerun menghasilkan output yang sama.
5. What limitation would matter at larger scale? Menyimpan seluruh himpunan
   `event_id` di memori tidak skalabel untuk dataset besar; pada volume tinggi
   dibutuhkan penyimpanan/indeks eksternal (mis. database atau dedup
   terdistribusi). Selain itu, jalur tunggal berbasis file belum menangani
   pemrosesan paralel, streaming real-time, maupun kegagalan parsial di tengah
   batch.


## Diagram Reproducibility

Architecture diagrams are maintained as PlantUML source files under
`diagrams/`. Rendered SVG/PNG files used as evidence should be generated
from those sources and retained with the submission.
