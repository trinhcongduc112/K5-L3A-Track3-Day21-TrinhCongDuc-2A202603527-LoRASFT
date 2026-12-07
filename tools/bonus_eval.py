#!/usr/bin/env python3
"""Bonus experiments: evaluate one adapter (or the base) WITHOUT touching the main deliverables in results/.

steps/3_compare.py always overwrites results/compare.json and results/adapted-*.json, so every bonus run goes
to its own folder instead:  results/bonus/<name>/<who>-<contract>-<mode>.json  (+ train_meta.json of the adapter).

    python tools/bonus_eval.py --name r4 --adapter adapters/r4                    # tool·zero + sql·few (default)
    python tools/bonus_eval.py --name both --adapter adapters/both --runs tool:zero sql:zero sql:few
    python tools/bonus_eval.py --name base --adapter none --runs tool:zero tool:few sql:few --limit 30

Same dev task IDs, same k, same temperature as step 3 (same labkit.evaluate.run), so the numbers are comparable
with each other. With --limit they are comparable only with other runs at the same --limit.
"""
import argparse
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from labkit import data, evaluate  # noqa: E402
from labkit.generate import HFBackend  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--name", required=True, help="folder under results/bonus/")
ap.add_argument("--adapter", required=True, help='adapter folder, or "none" for the base model')
ap.add_argument("--runs", nargs="+", default=["tool:zero", "sql:few"], help="contract:mode pairs")
ap.add_argument("--k", type=int, default=3)
ap.add_argument("--temperature", type=float, default=0.7)
ap.add_argument("--limit", type=int, help="first N dev tasks per contract (keep it equal across bonus runs)")
ap.add_argument("--batch", type=int, default=16)
ap.add_argument("--label", default="live", choices=["live", "recorded"])
a = ap.parse_args()

out = ROOT / "results" / "bonus" / a.name
out.mkdir(parents=True, exist_ok=True)
dev = [t for t in data.load_tasks() if t["split"] == "dev"]


def pick(c):
    ts = [t for t in dev if t["contract"] == c]
    return ts[: a.limit] if a.limit else ts


base = a.adapter.lower() == "none"
who = "base" if base else "adapted"
if all((out / f"{who}-{s.replace(':', '-')}.json").exists() for s in a.runs):
    print(f"{a.name}: mọi run đã có, bỏ qua")
    raise SystemExit(0)
be = HFBackend() if base else HFBackend(adapter=str(ROOT / a.adapter))
if not base:
    meta = ROOT / a.adapter / "train_meta.json"
    if meta.exists():
        shutil.copy(meta, out / "train_meta.json")

for spec in a.runs:
    c, mode = spec.split(":")
    if (out / f"{who}-{c}-{mode}.json").exists():      # resume: a finished run is never re-done
        print(f"đã có {a.name}/{who}-{c}-{mode}.json, bỏ qua")
        continue
    print(f"\n== {a.name} · {who} · {c} · {mode} ==", flush=True)
    r = evaluate.run(be, pick(c), c, mode=mode, k=a.k, temperature=a.temperature, batch_size=a.batch,
                     label="live" if base else a.label)
    r["name"] = f"{who}-{c}-{mode}"
    r["adapter"] = None if base else a.adapter
    r["limit"] = a.limit
    (out / f"{r['name']}.json").write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"   pass^k {r['pass_k']:.2f} · pass^1 {r['pass1']:.2f} · tok/solved {r['tokens_per_solved']}", flush=True)
