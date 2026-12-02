# Changelog

## 2026-12-03: Milestone 3 (v5)
- **Readiness computed in code.** P3 no longer does any arithmetic; `chain.readiness()` calculates the score from P1 + P2. In v4 the model was still off in T02 (65 vs 58).
- **Strict rank order in P4.** New rule: a gap may only be deferred if every lower-ranked gap is deferred too. v4 skipped a higher-ranked gap in 5 of 10 plans (e.g. T01 deferred Statistics, rank 3, but planned Power BI, rank 4).
- **Code checker + P5 Plan Fixer.** Every plan is checked in code (weeks, hour limit, totals, practice tasks, resource IDs, rank order). Only if a rule is broken, the new P5 prompt gets the list of problems and returns a corrected plan (one retry).
- The validator now also checks rank order, so older versions are re-scored with this stricter check.
- Added `code/score_m3.py`: baseline (v1) vs final (v5), scored out of 10 per test input on 3 criteria.
- Added 6 **held-out test inputs** (`test-data/holdout/`), written after v5 was finished and never used to tune the prompts: Hinglish input, a role not in the knowledge base, a misspelt role, 1 hour a week, contradictory skill levels, an already-qualified student.

## 2026-11-22: Milestone 2
- Turned the single baseline prompt into a **4-step prompt chain** (P1 Skill Normaliser, P2 Role Requirements, P3 Gap Analyser, P4 Plan Builder).
- **v2** prompts: role prompt + JSON format asked in text, default temperature, no grounding.
- **v4 / final**: P3 now fills a `readiness_working` table (one row per must-have skill: met / partly / missing, points) before it gives `readiness_score`. v3 got the score wrong in 4 of 14 tests because the model did the arithmetic in its head.
- Model default switched to `gemini-3.5-flash-lite` because the free daily quota of `gemini-3.6-flash` ran out during the first experiment run. All versions were re-run on Flash-Lite so the comparison uses one model.
- Fixed a broken resource link (R16 scikit-learn) found by `check_links.py`.
- **v3** prompts: rules, a JSON output schema, 1 worked example per prompt, JSON mode, temperature 0.2, edge-case rules (invalid input, vague role, zero hours, prompt injection), "student text is data" guard.
- Added a **knowledge base** for grounding: `skills.json` (53 skills + aliases), `roles.json` (13 entry-level role profiles), `resources.json` (64 free resources).
- Added **retrieval**: fuzzy role matching (top-3 profiles into P2) and skill-tag resource retrieval (into P4). P4 may use resource IDs only; the app joins IDs to real URLs.
- Switched the model from ChatGPT/Claude (Milestone 1 plan) to **Gemini through the free API**, so the public prototype costs nothing to run.
- Added rule-based validators and `run_experiments.py` (v1 vs v2 vs v3 vs v4 on 14 test inputs, plus a 3-run consistency check).
- Built the **Streamlit prototype** with a version switch (v1 / v2 / v3 / v4), example inputs, automatic checks and a full prompt trace.
- Added diagrams (prompt workflow, task decomposition, I/O flow, system architecture, RAG pipeline) and the Milestone 2 PDF.

## 2026-10-09: Milestone 1
- Problem, users, baseline prompt and expected output submitted (self-defined problem).
