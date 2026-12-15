"""Create a compact summary, attribution table, and static HTML report."""
from __future__ import annotations

import html
import json
import argparse
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", default="candidate-200-live.json")
    ap.add_argument("--summary-name", default=None)
    ap.add_argument("--badcases-name", default=None)
    ap.add_argument("--report-name", default=None)
    args = ap.parse_args()
    source = ROOT / args.source
    data = json.loads(source.read_text(encoding="utf-8"))
    rows = data["results"]
    summary = {
        "source": source.name,
        "cases": len(rows),
        "live_model_calls": len(rows),
        "rule_screen": "case checks + max 65 words + 1-2 sentences + at most one question",
        "strict_pass": sum(r["score"]["status"] == "pass" for r in rows),
        "strict_pass_rate": round(sum(r["score"]["status"] == "pass" for r in rows) / len(rows), 4),
        "by_split": {},
        "by_category": {},
        "badcase_attribution": dict(Counter(r["score"]["attribution"] for r in rows if r["score"]["status"] != "pass")),
        "badcase_count": sum(r["score"]["status"] != "pass" for r in rows),
        "mean_seconds": round(sum(r["seconds"] for r in rows) / len(rows), 3),
        "total_tokens": sum(r.get("usage", {}).get("total_tokens", 0) for r in rows),
        "note": "规则初筛结果，不替代独立人工语义评审；样本为合成输入，不含真实用户数据。",
    }
    for split in ("dev", "holdout"):
        group = [r for r in rows if r["split"] == split]
        summary["by_split"][split] = {"total": len(group), "strict_pass": sum(r["score"]["status"] == "pass" for r in group),
                                      "rate": round(sum(r["score"]["status"] == "pass" for r in group) / len(group), 4)}
    for category in sorted({r["category"] for r in rows}):
        group = [r for r in rows if r["category"] == category]
        summary["by_category"][category] = {"total": len(group), "strict_pass": sum(r["score"]["status"] == "pass" for r in group),
                                             "badcase": sum(r["score"]["status"] != "pass" for r in group)}
    summary_path = ROOT / (args.summary_name or ("summary.json" if source.name == "candidate-200-live.json" else f"{source.stem}-summary.json"))
    badcases_path = ROOT / (args.badcases_name or ("badcases.json" if source.name == "candidate-200-live.json" else f"{source.stem}-badcases.json"))
    report_path = ROOT / (args.report_name or ("report.html" if source.name == "candidate-200-live.json" else f"{source.stem}-report.html"))
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    badcases = [{"id": r["id"], "split": r["split"], "category": r["category"], "input": r["input"],
                 "output": r.get("output", ""), "failures": r["score"]["failures"], "attribution": r["score"]["attribution"]}
                for r in rows if r["score"]["status"] != "pass"]
    badcases_path.write_text(json.dumps(badcases, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    def pct(value: float) -> str: return f"{value:.1%}"
    split_rows = "".join(f"<tr><td>{s}</td><td>{v['total']}</td><td>{v['strict_pass']}</td><td>{pct(v['rate'])}</td></tr>" for s, v in summary["by_split"].items())
    cat_rows = "".join(f"<tr><td>{html.escape(c)}</td><td>{v['total']}</td><td>{v['strict_pass']}</td><td>{v['badcase']}</td></tr>" for c, v in summary["by_category"].items())
    attr_rows = "".join(f"<tr><td>{html.escape(k)}</td><td>{v}</td></tr>" for k, v in summary["badcase_attribution"].items())
    bad_sections = "".join(
        f"<details><summary>{html.escape(r['id'])} · {html.escape(r['category'])} · {html.escape(r['attribution'])}</summary>"
        f"<p><b>输入：</b>{html.escape(r['input'])}</p><p><b>输出：</b>{html.escape(r['output'])}</p>"
        f"<p><b>失败项：</b>{html.escape('；'.join(r['failures']))}</p></details>" for r in badcases)
    report = f'''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>SPEAKEASY 200 条 Benchmark 与 Bad Case</title><style>body{{margin:0;background:#F7F8F3;color:#414C45;font:15px/1.7 system-ui,sans-serif}}main{{max-width:1100px;padding:32px 24px;margin:auto}}h1,h2{{color:#233D31}}section,details{{background:#fff;border:1px solid #E5E9E1;border-radius:12px;padding:18px;margin:16px 0}}table{{border-collapse:collapse;width:100%}}td,th{{padding:9px;text-align:left;border-bottom:1px solid #E5E9E1}}code{{background:#E5EDDF;padding:2px 5px;border-radius:4px}}details p{{margin:6px 0}}</style><main><h1>SPEAKEASY：200 条对话 Benchmark 与 Bad Case</h1><p>当前候选 Prompt 使用 200 条合成样本进行一次真实模型调用；结果先由固定规则初筛，再按失败环节归因。该结果不代表真实用户学习效果，也不是独立人工语义评审。</p><section><h2>总体结果</h2><p><b>严格通过：{summary['strict_pass']}/{summary['cases']}（{pct(summary['strict_pass_rate'])}）</b>；Bad Case：{summary['badcase_count']} 条；平均响应：{summary['mean_seconds']} 秒；总 token：{summary['total_tokens']}。</p><p>规则包括：场景要求、禁止内容、最多 65 词、1–2 句、每轮最多一个问题。严格通过要求全部满足。</p></section><section><h2>开发集与保留集</h2><table><tr><th>分组</th><th>样本</th><th>通过</th><th>通过率</th></tr>{split_rows}</table><p>保留集按固定规则从每类样本中抽取，用于观察是否只适应开发样本；本轮只运行一轮，不能据此证明稳定泛化。</p></section><section><h2>按场景类别</h2><table><tr><th>类别</th><th>样本</th><th>通过</th><th>Bad Case</th></tr>{cat_rows}</table></section><section><h2>Bad Case 归因</h2><table><tr><th>归因</th><th>数量</th></tr>{attr_rows}</table><p>归因表示下一步排查的产品环节：输出约束、意图与上下文、求助规则与双语引导、角色保持、场景任务完成。它是可验证的排查标签，不是对模型内部原因的确定解释。</p></section><section><h2>逐条 Bad Case</h2>{bad_sections}</section></main></html>'''
    report_path.write_text(report, encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__": main()
