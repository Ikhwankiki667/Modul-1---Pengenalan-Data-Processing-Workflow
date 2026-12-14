# Modul 1 — Pengenalan Data Processing Workflow

Deliverable praktikum Modul 1: workflow dasar berbasis Docker Compose,
idempotency, failure/recovery, dan justifikasi arsitektur studi kasus.

## Artefak

| Artefak | Isi | Deliverable |
|---|---|---|
| 3 — Eksperimen & Analisis | Workflow CSV: processor → validator, duplicate test, failure injection, recovery | [Experiment Report](3.%20Artefak%20Praktikum/submission/experiment-report.md) |
| 4 — Tantangan Mandiri | Payment event stream, idempotency key `event_id`, atomic write | [Technical Justification](4.%20Artefak%20Studi%20Kasus/submission/technical-justification.md) |

## Hasil utama

- Normal run: processor dan validator berhasil; output tervalidasi.
- Uji duplikasi: `input-duplicate.csv` berisi 4 baris dengan `event_id 1001`
  muncul dua kali, tetapi output tetap **3 logical record**.
- Rerun: hash output identik, membuktikan proses idempotent.
- Failure injection: processor gagal dan validator tidak dijalankan; setelah
  `FAIL_MODE` dikembalikan ke `0`, recovery berhasil dan validasi lulus kembali.

## Struktur

```text
3. Artefak Praktikum/
  processor/            # kode processor
  validator/            # kode validator
  data/                 # input normal + duplicate
  submission/           # laporan + 6 screenshot evidence
  compose.yaml

4. Artefak Studi Kasus/
  student-starter/      # starter project + dataset
  submission/           # laporan, architecture.png, changed-files, 3 evidence
  submission-work/logs/ # log mentah
```

## Menjalankan ulang

Artefak 3:

```bash
cd "3. Artefak Praktikum"
docker compose config -q
docker compose up --abort-on-container-failure
docker compose logs
docker compose down
```

Failure injection: ubah `FAIL_MODE` menjadi `"1"` di `compose.yaml`, jalankan
ulang, lalu kembalikan ke `"0"`.

Artefak 4: salin
`4. Artefak Studi Kasus/submission/changed-files/processor/process.py` ke
`4. Artefak Studi Kasus/student-starter/processor/process.py`, lalu jalankan
Compose dari folder `student-starter/`.

## Catatan

- PDF materi dan file `desktop.ini` tidak disertakan.
- Screenshot evidence ada di folder `submission/evidence/` masing-masing artefak.
