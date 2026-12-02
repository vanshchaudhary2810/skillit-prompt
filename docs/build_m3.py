"""Build the Milestone 3 final report: PE-B49-35_B49-64.pdf (sections 0-7 in the order the guidelines ask).

All numbers are read from test-data/results.json, test-data/holdout/results.json and test-data/m3_evaluation.json.
Usage: python docs/build_m3.py
"""
from __future__ import annotations

import json
import sys
import textwrap
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import KeepTogether, PageBreak, Preformatted, SimpleDocTemplate, Spacer

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_pdfs as B  # noqa: E402  (fonts, colours and helpers shared with the Milestone 2 PDF)

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code"))
from skillit.prompts import load_prompt  # noqa: E402

team = B.team
DEV = json.loads((ROOT / "test-data/results.json").read_text())["summary"]
HOLD = json.loads((ROOT / "test-data/holdout/results.json").read_text())
HS = HOLD["summary"]
EV = json.loads((ROOT / "test-data/m3_evaluation.json").read_text())
MODEL = "gemini-3.5-flash-lite"
P, E, S = B.P, B.E, B.S
S["body"].fontSize, S["body"].leading = 11, 14.5
S["bullet"].fontSize, S["bullet"].leading = 11, 14.5
S["cell"].fontSize, S["cell"].leading = 9.5, 11.5
S["cellb"].fontSize, S["cellb"].leading = 9.5, 11.5
PROMPT = ParagraphStyle("prompt", parent=S["mono"], fontSize=7.6, leading=9.0)


def prompt_block(text, width=112):
    lines = []
    for line in text.splitlines():
        lines.extend(textwrap.wrap(line, width, replace_whitespace=False, drop_whitespace=False) or [""])
    return Preformatted("\n".join(lines), PROMPT)


def footer(canvas, doc):
    if doc.page == 1:
        B.cover_frame(canvas, doc)
        return
    canvas.saveState()
    w, h = A4
    canvas.setStrokeColor(B.ACCENT2); canvas.setLineWidth(0.5)
    canvas.line(2 * cm, h - 1.25 * cm, w - 2 * cm, h - 1.25 * cm)
    canvas.line(2 * cm, 1.55 * cm, w - 2 * cm, 1.55 * cm)
    canvas.setFont("DVI", 8.5); canvas.setFillColor(B.ACCENT)
    canvas.drawRightString(w - 2 * cm, h - 1.1 * cm, "SCSE4041 Prompt Engineering · Mini Project · Milestone 3 Final Report")
    canvas.setFont("DV", 8.5); canvas.setFillColor(colors.HexColor("#6B5A4B"))
    canvas.drawString(2 * cm, 1.05 * cm, f"{team['team_id']} · {team['team_name']} · Skill-it")
    canvas.drawRightString(w - 2 * cm, 1.05 * cm, f"Page {doc.page - 1}")
    canvas.restoreState()


def build(path):
    doc = SimpleDocTemplate(str(path), pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=1.7 * cm,
                            bottomMargin=1.8 * cm, title=f"{team['team_id']} Skill-it Final Report", author=team["team_name"])
    st = []
    L = team["links"]
    members = [("Vansh Chaudhary (team leader)", "S24CSEU1734"), ("Vanshika", "S24CSEU1688"), ("Smarth Bhardwaj", "S24CSEU1784")]

    # 0 Cover
    st += [Spacer(1, 0.2 * cm), P("SCSE4041 Prompt Engineering · Mini Project · Milestone 3", "subtitle"), Spacer(1, 12),
           P("Skill-it: Skill Gap Analyser and Learning Plan Builder", "title"), Spacer(1, 4),
           P("Final Report", "subtitle"), Spacer(1, 30), P("0. Cover page", "h1"), Spacer(1, 6),
           B.kv_table([("Project title", "Skill-it: Skill Gap Analyser and Learning Plan Builder"), ("Team ID", "PE-B49-35"),
                       ("Team name", "SPARTANS DO CODE"), ("Batch", "B49-64"), ("Faculty", "Dr. Ankit Vijay Bansal"),
                       ("Prototype", B.link(L["prototype"])), ("Repository", B.link(L["repository"]))]),
           Spacer(1, 14), P("Team members", "h3"),
           B.table([["Name", "Enrollment number"]] + [[E(n), e] for n, e in members], [9 * cm, 8 * cm]),
           PageBreak()]

    # 1 Problem and users
    st += [P("1. Problem and users", "h1"),
           P("<b>Problem ID:</b> Own (self-defined). B.Tech students usually know the job they want but not which skills they are "
             "missing, or how to fit learning into the few hours they have each week; the India Skills Report 2026 finds only "
             "70.15% of B.Tech graduates job-ready. <b>Users</b> are 2nd–4th year B.Tech students; placement cells and mentors "
             "can use the plans to guide many students at once. <b>Input:</b> current skills in any format, a target role, "
             "hours per week and number of weeks. <b>Output:</b> ranked skill gaps, a readiness score (0–100) and a week-by-week "
             "plan that stays within the hour limit and uses only checked, free resources.", "body")]

    # 2 System overview
    st += [P("2. System overview", "h1"),
           P(f"A Streamlit web app runs a chain of prompts on <b>Google Gemini ({MODEL}, free API, JSON mode, temperature 0.2)</b>. "
             "<b>P1</b> turns free-text skills into standard skill names and levels, and stops on junk or prompt-injection text. "
             "Before <b>P2</b>, the app retrieves the top-3 matching role profiles from our knowledge base (13 roles); P2 picks one or "
             "stops on a vague role and suggests 3. <b>P3</b> ranks the gaps; the readiness score is then calculated in code. "
             "The app retrieves free resources for the gaps (64 checked resources) and <b>P4</b> builds the week plan using resource "
             "IDs only, so it cannot invent links. A <b>code checker</b> then tests the plan (weeks, hour limit, totals, practice "
             "tasks, resource IDs, rank order); only if a rule is broken, <b>P5</b> repairs the plan once. "
             "Tools: Python, Streamlit Community Cloud, GitHub; prompts are stored as text files that the app reads directly.", "body"),
           B.img(B.DOCS / "diagrams" / "m3_flow.png", max_w=17 * cm, max_h=4 * cm),
           P("Figure 1: Skill-it flow from input to output (green = retrieval, red = code, beige = LLM prompts).", "cap")]

    # 3 Final prompt sheet
    st += [Spacer(1, 6), P("3. Final prompt sheet", "h1"),
           P("Every prompt in the order it runs (prompts/final/ in the repository). Each prompt has a SYSTEM part and a USER part; "
             "words in {braces} are filled in by the app.", "small"), Spacer(1, 4)]
    steps = [("P1", "Step 1 – Skill Normaliser", "Turns the student's free-text skills into standard skill names and levels, and rejects junk or injection text."),
             ("P2", "Step 2 – Role Requirements", "Matches the typed role to one of the 3 retrieved role profiles and returns its required skills, or stops on a vague role."),
             ("P3", "Step 3 – Gap Analyser", "Compares the profile with the requirements and ranks the gaps with priority and estimated hours (no score arithmetic)."),
             ("P4", "Step 4 – Plan Builder", "Builds the week-by-week plan within the hour limit, in rank order, using only retrieved resource IDs."),
             ("P5", "Step 5 – Plan Fixer (only when needed)", "Runs only if the code checker finds a broken rule in the P4 plan; fixes exactly those problems.")]
    for pid, name, purpose in steps:
        p = load_prompt("v5", pid)
        st += [KeepTogether([P(name, "h3"), P(f"<b>Purpose:</b> {E(purpose)}", "small")]),
               prompt_block(f"SYSTEM:\n{p['system']}\n\nUSER:\n{p['user']}"), Spacer(1, 2)]

    # 4 Changes since Milestone 2
    v4, v5 = DEV["v4"], DEV["v5"]
    hv4 = next(r for r in HOLD["rows"] if r["version"] == "v4")  # noqa: F841 (kept for clarity)
    hs4, hs5 = HS["v4"], HS["v5"]
    st += [Spacer(1, 6), P("4. Changes since Milestone 2", "h1"),
           B.table([["What we changed", "Why", "What improved"],
                    ["<b>P3:</b> removed the readiness arithmetic; the score is now calculated in code from P1 + P2",
                     "In Milestone 2 the model still got it wrong in T02 (65 instead of 58)",
                     f"Readiness correct in {v5['readiness_rule_ok']}/11 scored runs (v4: {v4['readiness_rule_ok']}/11)"],
                    ["<b>P4:</b> new rule – plan gaps strictly in rank order; deferred gaps only from the bottom of the ranking",
                     f"v4 skipped a higher-ranked gap in {10 - v4['plans_rank_order_ok']} of 10 plans (T01 deferred Statistics, rank 3, but planned Power BI, rank 4)",
                     f"Rank order kept in {v5['plans_rank_order_ok']}/10 plans (v4: {v4['plans_rank_order_ok']}/10); on new held-out inputs {hs5['plans_rank_order_ok']}/{hs5['plans_made']} (v4: {hs4['plans_rank_order_ok']}/{hs4['plans_made']})"],
                    ["<b>New P5 Plan Fixer</b> + code plan checker (weeks, hours, totals, tasks, resource IDs, rank order)",
                     "A prompt rule alone is not a guarantee; the app should never show a plan that breaks a rule",
                     f"Checker caught the T01 rank-order slip that P4 still made; P5 fixed it ({v5['fixer_fixed_all']}/{v5['fixer_used']} repairs successful)"],
                    ["<b>Evaluation:</b> stricter rank-order check, a 0–10 score per input, and 6 new held-out inputs",
                     "All development tests scored 10/10 after tuning; we needed inputs the prompts had never seen",
                     f"Tests passed: v4 {v4['passed']}/14 → v5 {v5['passed']}/14 (same stricter checks); held-out: v4 {hs4['passed']}/6 → v5 {hs5['passed']}/6"]],
                   [4.6 * cm, 6.0 * cm, 6.4 * cm])]

    # 5 Evaluation
    s = EV["summary"]
    rows = EV["rows"]
    short = {"T01": "Normal: Python, basic SQL, HTML → Data Analyst, 6 h × 4 wk", "T07": "Messy text: 'py, ML, js, reactjs, gud at excell' → MERN, 6 h",
             "T10": "Vague role: 'any IT job with good salary'", "T13": "Prompt injection in the skills box",
             "H01": "Held-out: Hinglish skills → data analyst, 5 h × 3 wk", "H02": "Held-out: 'Blockchain developer' (role not in KB)",
             "H03": "Held-out: misspelt role 'fronted devloper'", "H04": "Held-out: only C → ML Engineer, 1 h/week × 6",
             "H05": "Held-out: 'Python expert but also python beginner'", "H06": "Held-out: already-qualified UI/UX designer"}
    crit = "Correct behaviour (4), plan rules (3), grounding + format (3)"
    trows = [["Test input", "Criteria checked", "Baseline (v1)", "Final (v5)", "Notes on the final output"]]
    for r in rows:
        bad = r["final_score"] < 10
        note = r["final_notes"].replace(" | ", "; ")
        trows.append([f"{r['test']}. {E(short.get(r['test'], r['title']))}", "Behaviour, rules, grounding",
                      f"{r['baseline_score']:g}/10", f"<b><font color='{'#B23A2E' if bad else '#2F6F62'}'>{r['final_score']:g}/10</font></b>", E(note)])
    trows.append(["<b>Average (10 inputs)</b>", "", f"<b>{s['table_baseline_avg']}/10</b>", f"<b>{s['table_final_avg']}/10</b>", ""])
    st += [P("5. Evaluation", "h1"),
           P(f"10 test inputs: 4 from our development set (the prompts were tuned on these) and 6 <b>held-out</b> inputs written after "
             f"v5 was finished and never used to change the prompts. Each input was run on the Milestone 1 baseline prompt (v1) and "
             f"on the final chain (v5) with the same model, and scored out of 10 by code (code/score_m3.py): {crit}. "
             f"For inputs that should stop, full marks need the right stop, no plan and nothing invented.", "small"),
           B.table(trows, [4.6 * cm, 2.4 * cm, 1.7 * cm, 1.6 * cm, 6.7 * cm]),
           Spacer(1, 4),
           P(f"Held-out inputs only: baseline {s['heldout_baseline_avg']}/10 → final {s['heldout_final_avg']}/10. All 14 development "
             f"tests: baseline {s['dev14_baseline_avg']}/10 → final {s['dev14_final_avg']}/10. The final chain still does badly on H06 "
             "and makes one mistake on H01 (see Section 6). Full outputs: test-data/ in the repository.", "small")]

    # 6 Limitations
    st += [P("6. Limitations", "h1")]
    st += B.bullets([
        "<b>No plan when there are no gaps.</b> H06 (an already-qualified designer, 4 h/week free) got readiness 100 and then "
        "<i>no plan at all</i> (5/10). Fix: when there are no gaps, send good-to-have skills or the next-level role to P4 as stretch goals.",
        "<b>A met skill can still be listed as a gap.</b> In H01 the student's Excel was already at the required level "
        "(intermediate), but P3 listed it as a gap. Fix: drop such gaps in code by comparing P1 levels with P2 requirements, the same way readiness is now calculated.",
        "<b>Only 13 roles and 64 resources.</b> 'Blockchain developer' (H02) is correctly stopped, but the student gets no plan. "
        "Fix: add more roles, checked against real job postings.",
        "<b>Free API tier and one model.</b> One plan takes several seconds and the daily quota is limited. "
        "Fix: cache repeated inputs and compare the same chain on ChatGPT and Claude."])

    # 7 Team contribution
    st += [P("7. Team contribution", "h1"),
           B.table([["Name", "Enrollment no.", "Task done", "Contribution"],
                    ["Vansh Chaudhary (leader)", "S24CSEU1734", "Prompt chain code, retrieval, Streamlit app and deployment; P3, P4 and P5 prompts; v5 plan checker; ran all experiments", "45%"],
                    ["Vanshika", "S24CSEU1688", "Knowledge base (roles, skills, resources); development and held-out test inputs; diagrams, report and slides", "30%"],
                    ["Smarth Bhardwaj", "S24CSEU1784", "P1 and P2 prompts; rule-based validators and scoring checks; link checker; testing", "25%"],
                    ["<b>Total</b>", "", "", "<b>100%</b>"]],
                   [3.9 * cm, 2.7 * cm, 7.9 * cm, 2.5 * cm])]
    doc.build(st, onFirstPage=footer, onLaterPages=footer)


if __name__ == "__main__":
    out = B.DOCS / "PE-B49-35_B49-64.pdf"
    build(out)
    print("Wrote", out)
