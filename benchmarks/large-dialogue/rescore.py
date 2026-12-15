"""Re-score an existing raw run after a review of benchmark checks.

This does not call the model again; it applies the updated, versioned checks to
the same 200 raw outputs so a criterion correction is transparent and cheap.
"""
import hashlib
import json
from pathlib import Path
from run import score

ROOT = Path(__file__).resolve().parent
raw_path = ROOT / "candidate-200-live.json"
data = json.loads(raw_path.read_text(encoding="utf-8"))
cases = {c["id"]: c for c in json.loads((ROOT / "cases.json").read_text(encoding="utf-8"))}
for row in data["results"]:
    c = cases[row["id"]]
    row["score"] = score(c, row.get("output"), row.get("error"))
data["cases_sha256"] = hashlib.sha256((ROOT / "cases.json").read_bytes()).hexdigest()
data["checks_revision"] = "2026-12-15-reviewed"
raw_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(f"rescored {len(data['results'])} raw outputs")
