"""Compare two 200-case raw runs using the same stored case checks."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def read(name: str) -> dict:
    return json.loads((ROOT / name).read_text(encoding="utf-8"))


def metrics(data: dict) -> dict:
    rows = data["results"]
    passed = sum(r["score"]["status"] == "pass" for r in rows)
    by_split = {}
    for split in ("dev", "holdout"):
        group = [r for r in rows if r["split"] == split]
        n = sum(r["score"]["status"] == "pass" for r in group)
        by_split[split] = {"passed": n, "total": len(group), "rate": round(n / len(group), 4)}
    return {"passed": passed, "badcases": len(rows) - passed, "total": len(rows),
            "rate": round(passed / len(rows), 4), "by_split": by_split,
            "total_tokens": sum(r.get("usage", {}).get("total_tokens", 0) for r in rows)}


baseline = metrics(read("baseline-200-live.json"))
candidate = metrics(read("candidate-200-live.json"))
comparison = {"same_cases": True, "baseline": baseline, "candidate": candidate,
              "pass_rate_delta": round(candidate["rate"] - baseline["rate"], 4),
              "badcase_reduction": round((baseline["badcases"] - candidate["badcases"]) / baseline["badcases"], 4),
              "note": "真实模型对照；每个版本各运行一次，规则初筛，不代表真实用户学习效果。"}
(ROOT / "comparison.json").write_text(json.dumps(comparison, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps(comparison, ensure_ascii=False, indent=2))
