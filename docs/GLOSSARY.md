# Survey Fatigue Audit — Glossary

Terminology used in audit reports and the scoring engine.

---

## A

### Attention Check
A validation question (e.g., "Select 'strongly disagree' to confirm you're paying attention") used to flag inattentive respondents. Placement matters: an attention check after a high-fatigue zone produces *false* failures from genuine fatigue, not inattention.

---

## B

### Base Load
Sum of cognitive load points across all questions in the survey, normalised to a 0–30 scale. The starting point of the fatigue score before any penalties or bonuses.

### BIBD (Balanced Incomplete Block Design)
A randomisation strategy where each respondent sees only a subset of question blocks. Reduces effective survey length and per-respondent fatigue while preserving overall coverage.

### BRUSO Model
Question-quality framework: **B**rief, **R**elevant, **U**nambiguous, **S**pecific, **O**bjective. Used as a wording-quality reference.

---

## C

### CATA (Check-All-That-Apply)
Multi-answer multiple-choice question. Encoded in Qualtrics as `QuestionType=MC` + `Selector=MAVR/MAHR`. Above 5 options it incurs a size-based load penalty (+3 per extra option) due to scanning fatigue.

### Cluster Penalty
Points added when 3+ high-load questions appear in sequence. Respondents experience compounded effort instead of recovery between hard questions.

### Cognitive Load
The mental effort required to answer a question. Drives the question-type hierarchy:

| Type | Load |
|---|---:|
| SingleAnswer (radio) | 5 |
| MultipleAnswer (CATA) | 15 |
| Slider | 10 |
| Matrix | 30 |
| TextEntry (short) | 25 |
| RankOrder | 35 |
| TextEntryLong (essay) | 50 |

### Completion Rate
Percentage of respondents who start the survey and reach the end. Inverse of drop-off.

---

## D

### Density Penalty
Compounding penalty for stacked structural HIGH issues. Formula: `n × (n-1) × 2` where n is the count of structural HIGH issues.

| n | Penalty |
|---:|---:|
| 1 | 0 |
| 2 | +4 |
| 3 | +12 |
| 4 | +24 |
| 5 | +40 |
| 6 | +60 |

Wording HIGH issues are excluded from this count — they roll up under the Wording Penalty so the two penalties don't double-count.

### Display Logic
Conditional showing/hiding of questions based on prior responses. Reduces effective survey length per respondent and earns a Skip Logic Bonus.

### Double-Barrelled Question
A stem that combines two distinct concepts and forces a single answer (e.g., "I love cooking **and** baking"). Wording defect; respondents who feel differently about the two halves cannot answer accurately.

### Drop-off Rate
Percentage of respondents who start but abandon before finishing. Estimated from the fatigue score: base 10% + 0.4% per fatigue point above 30, capped at 70%.

---

## F

### Fatigue Hierarchy
Ranking of question types by cognitive load. Used to assign base load points (see Cognitive Load).

### Fatigue Risk Score
A 0–100 composite score where **lower = better**.

```
 0 ─────── 25 ─────── 50 ─────── 75 ─────── 100
LOW      MODERATE    HIGH      EXTREME   CRITICAL
```

Computed as:

```
Total = Base Load + Position + Cluster + Loop + Grid + Density + Wording − Skip Logic Bonus
```

Capped at 100.

---

## G

### Grid Complexity
Penalty based on matrix question size (rows × columns). Thresholds:

| Cells | Severity | Points |
|---:|---|---:|
| >50 | HIGH | +10 |
| >35 | MEDIUM | +6 |
| >20 | LOW | +3 |

---

## L

### Leading Question
A stem whose phrasing presupposes the answer (e.g., "Why is X the best…"). Wording defect; biases responses toward the implied conclusion.

### Loop / Loop-and-Merge
A question block that repeats N times for the same respondent (e.g., once per product). The biggest fatigue multiplier. Open-ended questions inside a loop are the worst pattern detected — flagged CRITICAL.

### Loop Penalty
Iterations × questions × avg load / 10. Scales linearly with iterations and capped at 30 points.

---

## M

### Matrix / Grid
Question that rates multiple items on the same scale at once (rows × columns). High base load (30) plus cell-count penalty.

---

## P

### Placeholder Stem / Choice
Unfinished question text or choices left in the published survey (e.g., "Click to write the question text"). Wording HIGH defect — respondent cannot answer.

### Position Multiplier
Cognitive load weighting based on question position in the survey:

| Position | Multiplier |
|---|---:|
| Q1–10 | ×1.0 |
| Q11–20 | ×1.2 |
| Q21–30 | ×1.5 |
| Q31+ | ×2.0 |

Reflects accumulating fatigue across the survey.

---

## Q

### QSF (Qualtrics Survey Format)
JSON export format from Qualtrics. Primary input format for this tool.

---

## R

### RankOrder
Question that asks respondents to drag-rank a list. O(n²) pairwise comparison load — punishing above 5 items. Adds +8 load per item beyond 5.

### Risk Level
Banded interpretation of the score:

| Score | Risk | Action |
|---|---|---|
| 0–25 | ✅ LOW | Launch immediately |
| 26–50 | ⚠️ MODERATE | Review and optimise |
| 51–75 | 🔴 HIGH | Major revisions needed |
| 76–100 | ❌ CRITICAL | Complete overhaul |

---

## S

### Skip Logic Bonus
Reduction subtracted from the total score for surveys that use DisplayLogic / branching to shorten the effective question count per respondent.

### Survey Drop-off
See Drop-off Rate.

---

## V

### Variance Collapse
Phenomenon where fatigued respondents straight-line (give the same answer repeatedly) regardless of question content. Particularly common in matrix grids appearing after a loop's second iteration.

---

## W

### Wording Penalty
Capped (max 25) penalty summing impacts from wording defects: placeholder stems/choices, leading language, double-barrels, broken Yes/No, mixed labels+numbers, agree/disagree-only scales, missing time anchors, vague stems, duplicates, etc.

Applied separately from the Density Penalty to avoid double-counting.

---

## Quick reference: severity → impact

| Severity | Typical impact |
|---|---|
| 🔴 HIGH | +3 to +10 per defect; counts toward density penalty (structural only) |
| 🟡 MEDIUM | +2 each; flagged but no compounding |
| 🟢 LOW | +0.5 each; cosmetic / hygiene |
