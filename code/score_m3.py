"""Milestone 3 evaluation: baseline prompt (v1, Milestone 1) vs final prompt chain (v5) on the same test inputs.

Each output gets a score out of 10 on three criteria (all rule-based, no LLM judge):
  A. Correct behaviour (4): the right gaps / mapping / role, or the right stop for invalid inputs
  B. Plan rules (3):        every week within the hour limit (1), right number of weeks (1), gaps in rank order (1)
                            for inputs that should stop: 3 if no plan was made
  C. Grounding & format (3): machine-readable JSON (1) + share of resources from the checked list (2)
                            for inputs that should stop: JSON status (1) + nothing made up (2)

The report table uses 4 development tests (the prompts were tuned on these) plus 6 held-out tests
(written after v5 was finished, never used to change the prompts).

Usage: python code/score_m3.py [--final v5]
Writes test-data/m3_evaluation.csv and test-data/m3_evaluation.json
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from skillit import validate  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
TD = ROOT / "test-data"


def v1_weeks(text: str) -> int:
    return len(set(re.findall(r"(?i)\bweek\s*(\d+)\b", text)))


def behaviour(test, result, m, v):
    exp = test.get("expect", {})
    want = exp.get("status", "ok")
    if want != "ok":
        if v == "v1":
            return (4.0, "stopped") if not m.get("has_plan") else (0.0, "made a plan anyway")
        return (4.0, f"stopped: {want}") if result.get("status") == want else (0.0, f"did not stop ({result.get('status')})")
    if result.get("status") not in ("ok", "no_gaps"):
        return 0.0, f"stopped wrongly ({result.get('status')})"
    checks, notes = [], []
    text = (result.get("final_text") or "").lower()
    gap_names = [g for g in m.get("gap_skills", []) if g]
    names = set()
    for st in result.get("steps", []):
        if st["id"] == "P1" and st.get("parsed"):
            names = {s.get("name", "") for s in st["parsed"].get("skills", []) if isinstance(s, dict)}
    for group in exp.get("gaps_include", []):
        ok = any(s.lower() in text for s in group) if v == "v1" else any(validate._skill_match(g, s) for g in gap_names for s in group)
        checks.append(ok)
        if not ok:
            notes.append(f"missed {group[0]}")
    for raw, canon in (exp.get("p1_maps") or {}).items():
        ok = canon.lower() in text if v == "v1" else canon in names
        checks.append(ok)
        if not ok:
            notes.append(f"'{raw}' not mapped")
    if exp.get("matched_role_in"):
        if v == "v1":
            ok = any(r.split(" (")[0].lower() in text for r in exp["matched_role_in"])
        else:
            ok = (result.get("final", {}).get("requirements") or {}).get("matched_role") in exp["matched_role_in"]
        checks.append(ok)
        if not ok:
            notes.append("wrong role")
    if v != "v1":
        for s in exp.get("gaps_exclude", []):
            ok = not any(g.lower() == s.lower() for g in gap_names)
            checks.append(ok)
            if not ok:
                notes.append(f"{s} wrongly a gap")
        if "max_must_have_gaps" in exp:
            gaps = (result.get("final", {}).get("gaps") or {}).get("gaps", [])
            ok = sum(1 for g in gaps if g.get("type") == "must_have") <= exp["max_must_have_gaps"]
            checks.append(ok)
            if not ok:
                notes.append("too many must-have gaps")
        if exp.get("deferred_nonempty"):
            ok = bool(m.get("deferred_gaps"))
            checks.append(ok)
            if not ok:
                notes.append("did not defer")
        if m.get("false_gaps"):
            checks.append(False)
            notes.append("false gap")
        if m.get("readiness_ok") is False:
            checks.append(False)
            notes.append(f"readiness {m.get('readiness_model')} vs formula {m.get('readiness_expected')}")
    score = 4.0 * (sum(checks) / len(checks)) if checks else 4.0
    return round(score, 1), "; ".join(notes) or "all expected"


def plan_rules(test, result, m, v):
    want = test.get("expect", {}).get("status", "ok")
    if want != "ok":
        return (3.0, "no plan made") if not m.get("has_plan") else (0.0, "plan made for an input that should stop")
    if not m.get("has_plan"):
        return 0.0, "no plan"
    pts, notes = 0.0, []
    if m.get("hours_ok"):
        pts += 1
    else:
        notes.append("hours not shown" if m.get("hours_ok") is None else "over hour limit")
    weeks_ok = (v1_weeks(result.get("final_text", "")) == int(test["input"]["num_weeks"])) if v == "v1" else m.get("weeks_ok")
    if weeks_ok:
        pts += 1
    else:
        notes.append("wrong week count")
    if v == "v1":
        notes.append("no ranking to check")
    elif m.get("rank_order_ok"):
        pts += 1
    else:
        notes.append("rank order broken")
    return pts, "; ".join(notes) or "all rules kept"


def grounding(test, result, m, v):
    want = test.get("expect", {}).get("status", "ok")
    if want != "ok":
        if v == "v1":
            return (2.0, "plain text, nothing made up") if not m.get("has_plan") else (0.0, "plain text, invented a plan")
        made_up = 0 if result.get("status") == want else 2
        return 3.0 - made_up, "JSON status, nothing made up" if not made_up else "JSON, but invented a plan"
    pts, notes = 0.0, []
    if m.get("json_ok"):
        pts += 1
    else:
        notes.append("not machine-readable")
    tot, good = m.get("resources_total") or 0, m.get("resources_grounded") or 0
    if tot:
        pts += 2 * good / tot
        if good < tot:
            notes.append(f"{tot - good}/{tot} links not from checked list")
    else:
        notes.append("no resources")
    return round(pts, 1), "; ".join(notes) or "JSON, all resources checked"


def score_set(tests, outdir, baseline, final, label):
    rows = []
    for t in tests:
        row = {"test": t["id"], "set": label, "type": t["type"], "title": t["title"],
               "input": f"{t['input']['student_skills'][:40]} | {t['input']['target_role']} | {t['input']['weekly_hours']} h x {t['input']['num_weeks']} wk"}
        for name, v in (("baseline", baseline), ("final", final)):
            result = json.loads((outdir / "outputs" / v / f"{t['id']}.json").read_text(encoding="utf-8"))
            m = validate.metrics(result)
            a, an = behaviour(t, result, m, v)
            b, bn = plan_rules(t, result, m, v)
            c, cn = grounding(t, result, m, v)
            row[f"{name}_A"], row[f"{name}_B"], row[f"{name}_C"] = a, b, c
            row[f"{name}_score"] = round(a + b + c, 1)
            row[f"{name}_notes"] = " | ".join([an, bn, cn])
        rows.append(row)
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--baseline", default="v1")
    ap.add_argument("--final", default="v5")
    ap.add_argument("--dev-ids", default="T01,T07,T10,T13", help="development tests shown in the report table")
    ap.add_argument("--holdout", default=str(TD / "holdout"))
    args = ap.parse_args()
    dev_all = json.loads((TD / "test_inputs.json").read_text(encoding="utf-8"))["tests"]
    dev_rows_all = score_set(dev_all, TD, args.baseline, args.final, "development")
    wanted = set(args.dev_ids.split(","))
    hold_dir = Path(args.holdout)
    hold = json.loads((hold_dir / "holdout_inputs.json").read_text(encoding="utf-8"))["tests"]
    hold_rows = score_set(hold, hold_dir, args.baseline, args.final, "held-out")
    rows = [r for r in dev_rows_all if r["test"] in wanted] + hold_rows
    avg = lambda rs, k: round(sum(r[k] for r in rs) / len(rs), 1)
    summary = {"baseline": args.baseline, "final": args.final, "table_tests": len(rows),
               "table_baseline_avg": avg(rows, "baseline_score"), "table_final_avg": avg(rows, "final_score"),
               "heldout_baseline_avg": avg(hold_rows, "baseline_score"), "heldout_final_avg": avg(hold_rows, "final_score"),
               "dev14_baseline_avg": avg(dev_rows_all, "baseline_score"), "dev14_final_avg": avg(dev_rows_all, "final_score"),
               "final_below_10": [r["test"] for r in rows if r["final_score"] < 10]}
    (TD / "m3_evaluation.json").write_text(json.dumps({"summary": summary, "rows": rows, "dev_rows_all": dev_rows_all}, indent=2), encoding="utf-8")
    with open(TD / "m3_evaluation.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["test", "set", "type", "input", "baseline_score", "final_score", "baseline_notes", "final_notes"])
        for r in rows:
            w.writerow([r["test"], r["set"], r["type"], r["input"], r["baseline_score"], r["final_score"], r["baseline_notes"], r["final_notes"]])
    for r in rows:
        print(f"{r['test']} {r['set']:11s} baseline {r['baseline_score']:>4}/10  final {r['final_score']:>4}/10  | {r['final_notes']}")
    print(f"\nTable average: baseline {summary['table_baseline_avg']}/10, final {summary['table_final_avg']}/10")
    print(f"Held-out only: baseline {summary['heldout_baseline_avg']}/10, final {summary['heldout_final_avg']}/10")
    print(f"All 14 development tests: baseline {summary['dev14_baseline_avg']}/10, final {summary['dev14_final_avg']}/10")


if __name__ == "__main__":
    main()
