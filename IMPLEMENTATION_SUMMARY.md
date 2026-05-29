# Implementation Summary

## Scope

Audit existing surveys for cognitive fatigue and wording defects. Read a Qualtrics QSF (or other supported export), parse the structure, score it, and report concrete fixes.

## Architecture

```
analyze_survey.py                CLI entry point
src/parsers/qualtrics.py         QSF → Survey/Question dataclasses
src/analyzers/
  ├── fatigue_scorer.py          Structural scoring (load, position, cluster,
  │                              loop, grid, density, skip-logic bonus)
  ├── wording.py                 Per-question wording defect detection
  └── report_formatter.py        Console output
```

## Scoring categories

| Category | Cap | Notes |
|---|---:|---|
| Base Load | 30 | Sum of question-type load, normalised |
| Position Penalty | 15 | High-load questions in late slots |
| Loop Penalty | 30 | Iterations × questions × avg load |
| Cluster Penalty | 20 | 3+ high-load questions in sequence |
| Grid Complexity | 15 | Matrix cell counts |
| Density Penalty | uncapped* | `n × (n-1) × 2` for n structural HIGH issues |
| Wording Penalty | 25 | Sum of wording-defect impacts, capped |
| Skip Logic Bonus | 10 | Subtracted from total |

*Total score capped at 100.

## Wording detectors

Implemented in `src/analyzers/wording.py`:

- Placeholder stems / choices ("Click to write…")
- Leading / loaded language
- Double-barrelled stems
- Duplicate choice values
- Broken Yes/No
- Mixed labels + numbers on a scale
- Agree/Disagree only (no midpoint)
- Missing time anchor on "How often"
- Singular framing on multi-answer questions
- Vague stems ("Elaborate.")
- Stray HTML entities, missing question marks

Wording HIGHs are excluded from the Density Penalty count so the two penalties don't double-count.

## Output

For each audit:

1. **Headline score** — 0–100, risk band, time/drop-off estimate
2. **Category breakdown** — per-category point contribution
3. **Issue list** — by severity (HIGH / MEDIUM / LOW) with question ID, position, description, recommendation
4. **Top fixes** — prioritised, with projected score after each tier

## Inputs supported

- Qualtrics QSF (priority — most common in research)
- Future: SurveyMonkey, Typeform exports (not yet implemented)

## Dependencies

See `requirements.txt`. Core: `pandas`, `numpy`, `jsonschema`. No external services or API keys required.

## Running

```bash
python analyze_survey.py path/to/survey.qsf
```

Or programmatically:

```python
from src.parsers.qualtrics import load_qsf
from src.analyzers.fatigue_scorer import analyze_survey

survey = load_qsf("survey.qsf")
report = analyze_survey(survey)
print(f"Score: {report.total_score:.1f}/100 ({report.risk_level})")
```
