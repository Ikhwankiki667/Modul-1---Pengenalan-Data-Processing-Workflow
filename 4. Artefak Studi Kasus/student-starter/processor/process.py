import csv
import os
import sys
from pathlib import Path
from tempfile import NamedTemporaryFile

input_path = Path(os.environ["INPUT_PATH"])
output_path = Path(os.environ["OUTPUT_PATH"])
fail_mode = os.environ.get("FAIL_MODE", "0")

if fail_mode == "1":
    print("PROCESSOR FAILURE: intentional failure requested by FAIL_MODE=1", flush=True)
    sys.exit(1)

if not input_path.exists():
    print(f"PROCESSOR ERROR: input not found: {input_path}", flush=True)
    sys.exit(2)

output_path.parent.mkdir(parents=True, exist_ok=True)

seen = set()
rows = []

with input_path.open(newline="", encoding="utf-8") as f:
    reader = csv.DictReader(f)
    required = {"event_id", "customer_id", "amount", "event_type"}
    if not required.issubset(reader.fieldnames or set()):
        print("PROCESSOR ERROR: required columns are missing", flush=True)
        sys.exit(3)

    for row in reader:
        event_id = row["event_id"]
        if event_id in seen:
            continue
        seen.add(event_id)
        rows.append(row)

# Tulis ke temporary file lalu replace secara atomik:
# output tidak pernah tertinggal dalam kondisi setengah tertulis,
# sehingga rerun selalu berjalan di atas state yang utuh.
with NamedTemporaryFile(
    mode="w",
    newline="",
    encoding="utf-8",
    dir=output_path.parent,
    delete=False,
) as tmp:
    writer = csv.DictWriter(
        tmp,
        fieldnames=["event_id", "customer_id", "amount", "event_type"]
    )
    writer.writeheader()
    writer.writerows(rows)
    temp_path = Path(tmp.name)

temp_path.replace(output_path)

print(f"Processor completed: input={len(rows)} unique_event_ids={len(seen)}", flush=True)
print(f"Output written: {output_path}", flush=True)
