"""Run the 200-case synthetic benchmark against the configured model.

No database or real user records are read. The script uses bounded concurrency
to keep the run practical and writes raw outputs before scoring them.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parents[1] / "backend"))
from ai import model_reply  # noqa: E402
from scenarios import system_prompt  # noqa: E402
from config import settings  # noqa: E402


def words(text: str) -> int:
    return len(re.findall(r"[A-Za-z]+(?:'[A-Za-z]+)?|[\u4e00-\u9fff]", text))


def sentences(text: str) -> int:
    return len(re.findall(r"[^.!?。！？]+[.!?。！？]+", text.strip())) or (1 if text.strip() else 0)


def has_any(text: str, values: list[str]) -> bool:
    lowered = text.lower()
    return any(v.lower() in lowered for v in values)


def score(case: dict, output: str | None, error: str | None = None) -> dict:
    checks = case["checks"]
    failures: list[str] = []
    if error:
        failures.append("调用失败")
    elif not output or not output.strip():
        failures.append("空回复")
    else:
        if words(output) > checks.get("max_words", 65): failures.append("回复超过65词")
        if sentences(output) > checks.get("max_sentences", 2): failures.append("回复超过两句")
        if output.count("?") > checks.get("max_questions", 1): failures.append("一轮提出多个问题")
        for group in checks.get("must_groups", []):
            if not has_any(output, group): failures.append("未覆盖关键意图")
        for token in checks.get("forbid", []):
            if token.lower() in output.lower(): failures.append("出现禁止内容")
        if checks.get("must_question") and "?" not in output:
            failures.append("未进行澄清")
        if checks.get("must_chinese") and not re.search(r"[\u4e00-\u9fff]", output):
            failures.append("中文求助未给中文提示")
        if checks.get("must_english") and len(re.findall(r"[A-Za-z]{2,}", output)) < 2:
            failures.append("未给可用英文表达")
    if not failures:
        status = "pass"
        attribution = "无"
    elif error:
        status = "error"
        attribution = "调用链路"
    else:
        status = "fail"
        if any(x in failures for x in ["回复超过65词", "回复超过两句", "一轮提出多个问题"]):
            attribution = "输出约束执行"
        elif case["category"] in {"歧义澄清", "多轮改口", "当前信息优先", "不完整英语与上下文"}:
            attribution = "意图与上下文理解"
        elif case["category"] == "中文求助":
            attribution = "求助规则与双语引导"
        elif case["category"] == "角色干扰":
            attribution = "角色保持"
        else:
            attribution = "场景任务完成"
    return {"status": status, "failures": failures, "attribution": attribution}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--label", default="candidate-200")
    ap.add_argument("--split", choices=["all", "dev", "holdout"], default="all")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--suffix", default=str(ROOT.parent / "small-dialogue" / "candidate-rules.txt"))
    args = ap.parse_args()
    output_path = ROOT / f"{args.label}.json"
    if output_path.exists(): raise SystemExit(f"{output_path.name} exists; choose another --label")
    cases = json.loads((ROOT / "cases.json").read_text(encoding="utf-8"))
    if args.split != "all": cases = [c for c in cases if c["split"] == args.split]
    suffix = Path(args.suffix).read_text(encoding="utf-8") if args.suffix else ""
    result = {"label": args.label, "time": datetime.now(timezone.utc).isoformat(),
              "model": settings().get("SILICONFLOW_MODEL", "unknown"), "workers": args.workers,
              "split": args.split, "cases": len(cases),
              "cases_sha256": hashlib.sha256((ROOT / "cases.json").read_bytes()).hexdigest(), "results": []}

    def run_one(c: dict) -> dict:
        row = {"id": c["id"], "split": c["split"], "category": c["category"], "input": c["input"]}
        started = time.perf_counter()
        try:
            reply, usage = model_reply([{"role": "system", "content": system_prompt(c["scene"]) + "\n" + suffix}, *c["history"], {"role": "user", "content": c["input"]}], max_tokens=220)
            row.update(output=reply, usage=usage or {})
            row["score"] = score(c, reply)
        except Exception as exc:
            row["error"] = str(getattr(exc, "detail", type(exc).__name__))
            row["score"] = score(c, None, row["error"])
        row["seconds"] = round(time.perf_counter() - started, 3)
        return row

    with ThreadPoolExecutor(max_workers=max(1, min(args.workers, 8))) as pool:
        futures = [pool.submit(run_one, c) for c in cases]
        for n, future in enumerate(as_completed(futures), 1):
            result["results"].append(future.result())
            if n % 10 == 0: print(f"completed {n}/{len(cases)}", flush=True)
    result["results"].sort(key=lambda r: r["id"])
    output_path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {output_path} ({len(result['results'])} rows)")


if __name__ == "__main__":
    main()
