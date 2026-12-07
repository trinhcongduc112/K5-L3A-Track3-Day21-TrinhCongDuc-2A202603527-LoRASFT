#!/usr/bin/env python3
"""Read results/ and print every number REPORT.md needs, formatted the way verify.py looks for them (2 decimals).
Also writes results/bonus/summary.md (sweep / target / both-contracts / export-kwargs tables) when bonus runs exist.

    python tools/summarize.py

It only reads JSON written by the step scripts and tools/bonus_eval.py: copy numbers from its output, never type them.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
R = ROOT / "results"
B = R / "bonus"


def load(p):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except Exception:
        return None


def f2(x):
    return "—" if x is None else f"{x:.2f}"


def tok(x):
    return "—" if x is None else f"{x:,}"


out = []
cmp_ = load(R / "compare.json")
if cmp_:
    c, o = cmp_["trained_contract"], cmp_["regression"]["contract"]
    best = load(R / f"base-{c}-{cmp_['best_base_prompt']}.json") or {}
    ad = load(R / f"adapted-{c}-zero.json") or {}
    out += ["## REPORT §3 (từ results/compare.json)", "",
            f"k = {cmp_['k']} · số task dev mỗi contract = {ad.get('n_tasks')} · label adapted = {ad.get('label')}", "",
            "| | prompt | pass^k | pass^1 | tokens / solved |", "|---|---|---|---|---|",
            f"| base (prompt tốt nhất) | {cmp_['best_base_prompt']} | {f2(cmp_['pass_k']['base_best'])} | "
            f"{f2(best.get('pass1'))} | {tok(cmp_['tokens_per_solved']['base_best'])} |",
            f"| adapted | zero | {f2(cmp_['pass_k']['adapted'])} | {f2(ad.get('pass1'))} | "
            f"{tok(cmp_['tokens_per_solved']['adapted'])} |",
            f"| regression: {o} (few) | base → adapted | {f2(cmp_['regression']['base'])} → "
            f"{f2(cmp_['regression']['adapted'])} (Δ {cmp_['regression']['delta']:+.2f}) | | |", "",
            "Mọi run base / adapted:", "", "| run | pass^k | pass^1 | format | prompt tok/call | tok/solved | label |",
            "|---|---|---|---|---|---|---|"]
    for p in sorted(R.glob("*.json")):
        if p.stem.startswith(("base-", "adapted-")):
            r = load(p)
            out.append(f"| {p.stem} | {f2(r['pass_k'])} | {f2(r['pass1'])} | {f2(r['format'])} | "
                       f"{r['prompt_tokens_per_call']} | {tok(r['tokens_per_solved'])} | {r['label']} |")
    out.append("")

meta = load(R / "train_meta.json") or load(ROOT / "adapters" / "n21-lora" / "train_meta.json")
if meta:
    cfg = meta["config"]
    ll = meta.get("loss_log") or []
    out += ["## REPORT §2 (từ train_meta.json của adapter chính)", "",
            f"r={cfg['r']} · α={cfg['alpha']} · target={cfg['target_modules']} · lr={cfg['lr']} · epochs={cfg['epochs']}"
            f" · contracts={cfg['contracts']} · rows={meta['dataset'].get('rows')} · "
            f"supervised share={meta['dataset'].get('supervised_share', 0):.1%} · trainable params="
            f"{meta['trainable_params']:,} · thời gian={meta['wall_s'] / 60:.1f} phút · "
            f"loss {ll[0]['loss'] if ll else '—'} → {ll[-1]['loss'] if ll else '—'}", ""]

ex = load(R / "export.json")
if ex:
    out += ["## REPORT §4 (từ results/export.json)", "",
            f"template_in_gguf={ex['template_in_gguf']} · same_task_ids={ex['same_task_ids']} · "
            f"template_kwargs_sent={ex['template_kwargs_sent']}", "", "| file | MB | pass^k | pass^1 | format |",
            "|---|---|---|---|---|"]
    out += [f"| {f['file']} | {f['size_mb'] or '—'} | {f2(f['pass_k'])} | {f2(f['pass1'])} | {f2(f['format'])} |"
            for f in ex["files"]]
    out.append("")

# ---- bonus
bonus = []
if B.exists():
    rows = []
    for d in sorted(p for p in B.iterdir() if p.is_dir()):
        m = load(d / "train_meta.json")
        runs = {p.stem: load(p) for p in d.glob("*.json") if p.stem.startswith(("base-", "adapted-"))}
        if not runs:
            continue
        cfg = (m or {}).get("config", {})
        ll = (m or {}).get("loss_log") or []
        g = lambda k: runs.get(k) or {}
        limits = {r.get("limit") for r in runs.values()}
        rows.append(
            f"| {d.name} | {cfg.get('r', '—')} | {cfg.get('alpha', '—')} | {cfg.get('lr', '—')} | "
            f"{cfg.get('target_modules', '—')} | {'+'.join(cfg.get('contracts', [])) or '—'} | "
            f"{tok((m or {}).get('trainable_params'))} | {(m or {}).get('dataset', {}).get('rows', '—')} | "
            f"{(m or {}).get('wall_s', 0) / 60:.1f} | {ll[-1]['loss'] if ll else '—'} | "
            f"{f2(g('adapted-tool-zero').get('pass_k') if 'adapted-tool-zero' in runs else g('base-tool-zero').get('pass_k'))} | "
            f"{f2(g('adapted-tool-zero').get('pass1'))} | {tok(g('adapted-tool-zero').get('tokens_per_solved'))} | "
            f"{f2(g('adapted-sql-few').get('pass_k') if 'adapted-sql-few' in runs else g('base-sql-few').get('pass_k'))} | "
            f"{f2(g('adapted-sql-zero').get('pass_k'))} | {','.join(str(x) for x in limits)} |")
    if rows:
        bonus += ["## Bonus · mọi adapter trên cùng dev task IDs", "",
                  "Mỗi dòng: một thư mục results/bonus/<tên>. Chỉ so các dòng có cùng `limit` (cùng task IDs).", "",
                  "| run | r | α | lr | target | contracts | trainable | rows | train phút | loss cuối | "
                  "tool·zero pass^k | tool·zero pass^1 | tool tok/solved | sql·few pass^k | sql·zero pass^k | limit |",
                  "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|", *rows, ""]
    nt = load(B / "export-no-template-kwargs" / "export.json")
    if nt:
        bonus += ["## Bonus · export với --no-template-kwargs (không gửi enable_thinking=false)", "",
                  "| file | MB | pass^k | pass^1 | format |", "|---|---|---|---|---|"]
        bonus += [f"| {f['file']} | {f['size_mb'] or '—'} | {f2(f['pass_k'])} | {f2(f['pass1'])} | {f2(f['format'])} |"
                  for f in nt["files"]]
        for p in sorted((B / "export-no-template-kwargs").glob("export-*.json")):
            r = load(p)
            bonus.append(f"\n`{p.stem}`: prompt tok/call {r['prompt_tokens_per_call']} · tok/solved "
                         f"{tok(r['tokens_per_solved'])} · lỗi hay gặp: {r.get('failures')}")
        bonus.append("")
    if bonus:
        (B / "summary.md").write_text("# Bonus (sinh bởi tools/summarize.py)\n\n" + "\n".join(bonus), encoding="utf-8")

print("\n".join(out + bonus) if out or bonus else "results/ còn trống: chạy bước 3 trước.")
