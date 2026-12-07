#!/usr/bin/env python3
"""Build the step-3 deliverables (results/base-*.json, adapted-*.json, compare.json, summary.md) from the runs in
results/bonus/base and results/bonus/main, with exactly the verdict logic of steps/3_compare.py.

Why: the full 60-task steps/3_compare.py run hit CUDA OOM on a T4 (base·few, batch 16) and there was no time left
to re-run it before the deadline. results/bonus/{base,main} were produced by tools/bonus_eval.py, which calls the
same labkit.evaluate.run with the same prompts, k = 3, temperature 0.7, on the first 30 dev tasks per contract,
all live. Nothing is re-scored or edited here: each run JSON is copied as-is plus provenance fields.

    python tools/assemble_compare.py
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
R, B = ROOT / "results", ROOT / "results" / "bonus"

PLAN = [  # (source, deliverable name) — the default plan of steps/3_compare.py, trained contract = tool
    (B / "base" / "base-tool-zero.json", "base-tool-zero"),
    (B / "base" / "base-tool-few.json", "base-tool-few"),
    (B / "base" / "base-sql-few.json", "base-sql-few"),
    (B / "main" / "adapted-tool-zero.json", "adapted-tool-zero"),
    (B / "main" / "adapted-sql-few.json", "adapted-sql-few"),
]
results = []
for src, name in PLAN:
    r = json.loads(src.read_text(encoding="utf-8"))
    r["name"] = name
    r["source"] = str(src.relative_to(ROOT))
    r["assembled_by"] = "tools/assemble_compare.py (3_compare.py OOM on full dev; same evaluate.run, first 30 tasks)"
    if name.startswith("adapted"):
        r["adapter_origin"] = "student"
        r["evaluation"] = "live"
    (R / f"{name}.json").write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")
    results.append(r)

trained, other = "tool", "sql"
best = max((r for r in results if r["name"].startswith("base") and r["contract"] == trained), key=lambda r: r["pass_k"])
ad = next(r for r in results if r["name"] == f"adapted-{trained}-zero")
reg_b = next(r for r in results if r["name"] == f"base-{other}-few")
reg_a = next(r for r in results if r["name"] == f"adapted-{other}-few")
assert ad["task_ids"] == best["task_ids"], "base and adapted must be scored on the same task IDs"
assert reg_a["task_ids"] == reg_b["task_ids"]
assert len({(r["k"], r["temperature"], r["n_tasks"]) for r in results}) == 1, "same k / temperature / tasks everywhere"
verdict = {
    "trained_contract": trained, "best_base_prompt": best["mode"], "k": ad["k"],
    "pass_k": {"base_best": best["pass_k"], "adapted": ad["pass_k"]},
    "tokens_per_solved": {"base_best": best["tokens_per_solved"], "adapted": ad["tokens_per_solved"]},
    "regression": {"contract": other, "base": reg_b["pass_k"], "adapted": reg_a["pass_k"],
                   "delta": round(reg_a["pass_k"] - reg_b["pass_k"], 4)},
    "n_tasks_per_contract": ad["n_tasks"],
    "assembled_from": [str(s.relative_to(ROOT)) for s, _ in PLAN],
}
(R / "compare.json").write_text(json.dumps(verdict, indent=1), encoding="utf-8")


def table(rows):  # same columns as labkit.evaluate.table, without importing the evaluation stack
    head = ("| run | contract | mode | pass^1 | pass^k | format | prompt tok/call | tok/solved | label |\n"
            "|---|---|---|---|---|---|---|---|---|")
    return head + "\n" + "\n".join(
        f"| {r['name']} | {r['contract']} | {r['mode']} | {r['pass1']:.2f} | {r['pass_k']:.2f} | {r['format']:.2f} | "
        f"{r['prompt_tokens_per_call']} | {r['tokens_per_solved'] if r['tokens_per_solved'] else '—'} | {r['label']} |"
        for r in rows)


md = ("# Kết quả bước 3\n\nGhép từ results/bonus/{base,main} bởi tools/assemble_compare.py: 30 dev task đầu mỗi contract, "
      "k = 3, temperature 0.7, live (lần chạy 3_compare.py trên đủ 60 task bị CUDA OOM).\n\n"
      + table(results) + "\n\n```json\n" + json.dumps(verdict, indent=1) + "\n```\n")
(R / "summary.md").write_text(md, encoding="utf-8")
print(md)
