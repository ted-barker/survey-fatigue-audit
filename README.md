# Survey Fatigue Audit

Audit existing surveys (Qualtrics QSF and similar) for two orthogonal quality problems:

1. **Cognitive fatigue** — structural patterns that drive drop-off (loops, grids, long ranks, essay clusters, position effects)
2. **Wording defects** — question-level flaws that invalidate responses even if respondents finish (placeholders, leading stems, broken scales, double-barrels, duplicate choices)

Produces a **0–100 fatigue risk score** (lower = better), a category breakdown, an issue list with severities, and a prioritised fix list.

---

## Quick start

```bash
git clone https://github.com/ted-barker/survey-fatigue-audit.git
cd survey-fatigue-audit
pip install -r requirements.txt

python analyze_survey.py path/to/your-survey.qsf
```

Output: full audit report to stdout. Optionally write a Markdown report to `data/outputs/`.

---

## Score interpretation

```
 0 ─────── 25 ─────── 50 ─────── 75 ─────── 100
LOW      MODERATE    HIGH      EXTREME   CRITICAL
✅         ⚠️         🔴         ❌         💀
```

**Lower score = less fatigue = better design.**

| Score | Risk | Action |
|---|---|---|
| 0–25 | ✅ LOW | Launch immediately |
| 26–50 | ⚠️ MODERATE | Review and optimise |
| 51–75 | 🔴 HIGH | Major revisions needed |
| 76–100 | ❌ CRITICAL | Complete overhaul |

---

## What it detects

### Structural fatigue

- **Question type load** — single-choice (5) → CATA (15) → matrix (30) → rank (35) → essay (50)
- **Size escalation** — RankOrder >5 items adds +8 per extra (O(n²) comparisons); CATA >5 options adds +3 per extra
- **Position penalty** — high-load questions in late slots (Q11+ ×1.2, Q21+ ×1.5, Q31+ ×2.0)
- **Loop penalty** — iterations × questions × avg load; open-ended in a loop is the worst pattern
- **Cluster penalty** — 3+ high-load questions in a row
- **Grid complexity** — matrix cell count (>50 = HIGH, >35 = MEDIUM)
- **Density penalty** — structural HIGH issues compound: `n × (n-1) × 2`. 6 HIGH issues = +60.
- **Skip logic bonus** — DisplayLogic / branching reduces the effective score

### Wording defects

| Defect | Severity | Impact |
|---|---|---|
| Placeholder stem ("Click to write…") | HIGH | +5 |
| Placeholder choices | HIGH | +4 |
| Leading / loaded language | HIGH | +4 |
| Double-barrelled stem ("X and Y") | HIGH | +3 |
| Duplicate choice value | HIGH | +3 |
| Broken Yes/No (missing Yes or No) | HIGH | +4 |
| Mixed labels + numbers on a scale | HIGH | +4 |
| Agree/Disagree only (no midpoint) | MEDIUM | +2 |
| Missing time anchor on "How often" | MEDIUM | +2 |
| Singular framing on multi-answer | MEDIUM | +2 |
| Vague stem ("Elaborate.") | MEDIUM | +2 |
| Stray HTML entities | LOW | +0.5 |
| Missing question mark | LOW | +0.5 |

Wording penalty is capped at 25. Wording HIGHs are excluded from the structural Density Penalty so the two don't double-count.

---

## Project structure

```
survey-fatigue-audit/
├── analyze_survey.py              # CLI entry point
├── src/
│   ├── parsers/qualtrics.py       # QSF parser
│   └── analyzers/
│       ├── fatigue_scorer.py      # Structural scoring engine
│       ├── wording.py             # Wording-defect analyzer
│       └── report_formatter.py    # Console report
├── data/
│   ├── sample-surveys/            # Example QSFs
│   └── outputs/                   # Generated audit reports
├── docs/                          # Glossary, methodology
└── .claude/CLAUDE.md              # Source of truth for scoring rules
```

---

## Why fatigue audits matter

**Research evidence:**
- Walr study (UK, n=1,000): "Don't know" responses rose 50% by loop iteration 3
- Variance collapse: respondents give the same answer repeatedly during fatigue
- Drop-off is concentrated early, not linear

**Frameworks used:**
- BRUSO model (Brief, Relevant, Unambiguous, Specific, Objective)
- Fatigue hierarchy by question type
- Six strategies to reduce fatigue: cut loops, front-load, skip logic, randomise, break up multi-selects, manage perceived value

---

## Citation

```bibtex
@software{survey_fatigue_audit,
  title = {Survey Fatigue Audit},
  author = {Barker, Ted},
  year = {2026},
  url = {https://github.com/ted-barker/survey-fatigue-audit}
}
```
