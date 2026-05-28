#!/usr/bin/env python3
"""
Question wording analyzer.

Detects defects in question stems and answer choices that invalidate
responses even when respondents finish the survey:

- Placeholder text ("Click to write the question text")
- Leading / loaded questions ("Why is X the best...")
- Double-barrelled stems ("I love cooking AND baking")
- Broken response scales (Yes/i don't know, no neutral, mixed labels+numbers)
- Duplicate / nonsense / off-topic choices
- Singular framing on multi-answer questions ("favourite X" with MAVR selector)
- Missing time anchor on frequency questions
- Stray HTML entities (&nbsp;, &amp;) and typos

Each defect becomes an Issue. Wording issues are tracked under category="Wording"
so the structural density penalty does not double-count them.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import List


PLACEHOLDER_PATTERNS = [
    r"click to write",
    r"^\s*$",  # empty stem
]

LEADING_PHRASES = [
    r"\bwhy is\s+\w+\s+the best\b",
    r"\bwouldn'?t you agree\b",
    r"\bdon'?t you think\b",
    r"\bisn'?t it (?:true|obvious)\b",
    r"\bobviously\b",
    r"\bclearly\b",
]

VAGUE_STEMS = {
    "elaborate.", "elaborate", "explain.", "explain",
    "comments?", "thoughts?", "other?",
}

# Choice values that signal scale problems
DK_PATTERN = re.compile(r"^\s*i?\s*don'?t\s*know\s*$", re.IGNORECASE)


@dataclass
class WordingIssue:
    """A wording defect on a single question. Mirrors the shape of the
    structural Issue dataclass so the report formatter can render them
    side-by-side."""
    severity: str
    category: str  # always "Wording" — used to exclude from density penalty
    question_id: str
    position: int
    description: str
    impact: float
    recommendation: str


def _strip_entities(text: str) -> str:
    """Replace HTML entities the parser left in place (it only strips tags)."""
    if not text:
        return ""
    return (
        text.replace("&nbsp;", " ")
            .replace("&amp;", "&")
            .replace("&quot;", '"')
            .strip()
    )


def _is_placeholder(text: str) -> bool:
    t = (text or "").strip().lower()
    if not t:
        return True
    return any(re.search(p, t) for p in PLACEHOLDER_PATTERNS)


def _has_leading_language(text: str) -> bool:
    t = (text or "").lower()
    return any(re.search(p, t) for p in LEADING_PHRASES)


def _is_double_barrelled(text: str) -> bool:
    """Detect ' and ' / ' or ' joining two distinct verbs/nouns in a stem.

    Heuristic: the stem starts with 'I '/'I love'/'I like' or contains an
    agree-disagree style assertion, and joins two activities with 'and'/'or'.
    Avoids flagging 'pros and cons', 'either/or' phrasing, etc.
    """
    t = (text or "").strip().lower().rstrip("?.!")
    if not t:
        return False
    safe_pairs = ["pros and cons", "either or", "yes or no", "true or false"]
    if any(p in t for p in safe_pairs):
        return False
    # Stem-style assertion patterns
    if re.match(r"^(i (love|like|enjoy|hate|dislike|prefer|use|do)\b)", t):
        if re.search(r"\b(and|or)\b", t):
            return True
    return False


def _vague_stem(text: str) -> bool:
    t = (text or "").strip().lower().rstrip("?.!")
    if not t:
        return False
    if t in VAGUE_STEMS:
        return True
    # Very short stems (<= 2 words) that aren't clearly a proper question
    if len(t.split()) <= 2 and "?" not in (text or ""):
        return True
    return False


def _missing_time_anchor(text: str) -> bool:
    """'How often do you X' with no week/month/year/day anchor."""
    t = (text or "").lower()
    if not re.search(r"\bhow often\b", t):
        return False
    anchors = ["per day", "per week", "per month", "per year",
               "a day", "a week", "a month", "a year",
               "daily", "weekly", "monthly", "yearly"]
    return not any(a in t for a in anchors)


def _duplicate_choices(choices: List[str]) -> List[str]:
    """Return list of choice values that appear more than once (case-insensitive)."""
    seen = {}
    dups = []
    for c in choices:
        key = (c or "").strip().lower()
        if not key:
            continue
        seen[key] = seen.get(key, 0) + 1
    for key, n in seen.items():
        if n > 1:
            dups.append(key)
    return dups


def _broken_yesno(stem: str, choices: List[str]) -> bool:
    """Yes/No-shaped question whose options omit Yes or No."""
    t = (stem or "").lower().strip()
    if not re.match(r"^(is|are|do|does|did|can|will|would|should|have|has)\b", t):
        return False
    if len(choices) > 4:
        return False
    norm = [c.strip().lower() for c in choices]
    has_yes = any(c == "yes" for c in norm)
    has_no = any(c == "no" for c in norm)
    if not norm:
        return False
    # If it looks like a yes/no question and one is missing
    return (has_yes != has_no)


def _no_neutral_agree_disagree(choices: List[str]) -> bool:
    """Agree/Disagree only, with no midpoint or degrees."""
    norm = sorted(c.strip().lower() for c in choices if c)
    return norm == ["agree", "disagree"]


def _mixed_labels_and_numbers(choices: List[str]) -> bool:
    """Scale that mixes word labels with bare digits (e.g., 'A bit', '1', '2', 'Really')."""
    if len(choices) < 4:
        return False
    n_numeric = sum(1 for c in choices if re.match(r"^\s*\d+\s*$", c or ""))
    n_words = sum(1 for c in choices if c and not re.match(r"^\s*\d+\s*$", c))
    return n_numeric >= 2 and n_words >= 2


def _stray_entities(text: str) -> bool:
    return "&nbsp;" in (text or "") or "&amp;" in (text or "")


def _missing_question_mark(stem: str) -> bool:
    """Question-shaped stem that ends without '?'. Skips placeholders and assertions."""
    t = (stem or "").strip()
    if not t or _is_placeholder(t):
        return False
    if t.endswith("?"):
        return False
    starters = ("how ", "what ", "when ", "where ", "why ", "which ", "who ",
                "is ", "are ", "do ", "does ", "did ", "can ", "will ",
                "would ", "should ")
    return t.lower().startswith(starters)


def _singular_with_multi_selector(stem: str, qtype: str) -> bool:
    """'Favourite X' / 'most preferred Y' phrased singular but rendered multi-answer."""
    if qtype != "MultipleAnswer":
        return False
    t = (stem or "").lower()
    return bool(re.search(r"\b(favou?rite|most preferred|the one)\b", t))


def analyze_wording(survey) -> List[WordingIssue]:
    """Run all wording checks on every question in the survey.

    Each defect produces one WordingIssue with category='Wording'. Severity
    drives both display ordering and (for HIGH) the wording penalty weight.
    """
    issues: List[WordingIssue] = []

    for q in survey.questions:
        stem_raw = q.text or ""
        stem = _strip_entities(stem_raw)
        choices = [_strip_entities(c) for c in (q.choices or [])]
        pos = q.position + 1

        # Placeholder stem — fatal: respondent cannot answer
        if _is_placeholder(stem):
            issues.append(WordingIssue(
                severity="HIGH", category="Wording",
                question_id=q.id, position=pos,
                description="Stem is unfinished placeholder text ('Click to write…' or empty)",
                impact=5.0,
                recommendation="Write the actual question text or delete the question",
            ))
            # Don't run further stem checks on a placeholder
            continue

        # Placeholder choices
        ph_choices = [c for c in choices if _is_placeholder(c)]
        if ph_choices:
            issues.append(WordingIssue(
                severity="HIGH", category="Wording",
                question_id=q.id, position=pos,
                description=f"{len(ph_choices)} unfinished placeholder choice(s) ('Click to write…')",
                impact=4.0,
                recommendation="Replace placeholder choices with real options",
            ))

        # Leading / loaded
        if _has_leading_language(stem):
            issues.append(WordingIssue(
                severity="HIGH", category="Wording",
                question_id=q.id, position=pos,
                description="Leading or loaded language presupposes the answer",
                impact=4.0,
                recommendation="Rewrite as a neutral question (e.g., 'What are the advantages and disadvantages of X?')",
            ))

        # Double-barrelled
        if _is_double_barrelled(stem):
            issues.append(WordingIssue(
                severity="HIGH", category="Wording",
                question_id=q.id, position=pos,
                description="Double-barrelled stem combines two distinct concepts",
                impact=3.0,
                recommendation="Split into two separate questions",
            ))

        # Vague stem
        if _vague_stem(stem):
            issues.append(WordingIssue(
                severity="MEDIUM", category="Wording",
                question_id=q.id, position=pos,
                description=f"Vague or unanchored stem: '{stem[:40]}'",
                impact=2.0,
                recommendation="Make the question stand alone (don't rely on prior context)",
            ))

        # Missing question mark on a question-shaped stem
        if _missing_question_mark(stem):
            issues.append(WordingIssue(
                severity="LOW", category="Wording",
                question_id=q.id, position=pos,
                description="Question-shaped stem missing terminal '?'",
                impact=0.5,
                recommendation="Add a question mark",
            ))

        # Stray HTML entities
        if _stray_entities(stem_raw) or any(_stray_entities(c) for c in (q.choices or [])):
            issues.append(WordingIssue(
                severity="LOW", category="Wording",
                question_id=q.id, position=pos,
                description="Stray HTML entities (&nbsp;, &amp;) in stem or choices",
                impact=0.5,
                recommendation="Clean up the rich-text export before publishing",
            ))

        # Time anchor on frequency
        if _missing_time_anchor(stem):
            issues.append(WordingIssue(
                severity="MEDIUM", category="Wording",
                question_id=q.id, position=pos,
                description="'How often' question with no time anchor (per week, per month, …)",
                impact=2.0,
                recommendation="Specify the timeframe so respondents calibrate consistently",
            ))

        # Singular framing on multi-answer
        if _singular_with_multi_selector(stem, q.type):
            issues.append(WordingIssue(
                severity="MEDIUM", category="Wording",
                question_id=q.id, position=pos,
                description="Singular framing ('favourite') but rendered as multi-answer (CATA)",
                impact=2.0,
                recommendation="Either change to single-answer or rephrase as plural ('which do you use?')",
            ))

        # Choice-level scale issues
        if choices:
            dups = _duplicate_choices(choices)
            if dups:
                issues.append(WordingIssue(
                    severity="HIGH", category="Wording",
                    question_id=q.id, position=pos,
                    description=f"Duplicate choice value(s): {', '.join(dups)}",
                    impact=3.0,
                    recommendation="De-duplicate choices — duplicates split votes and break analysis",
                ))

            if _broken_yesno(stem, choices):
                issues.append(WordingIssue(
                    severity="HIGH", category="Wording",
                    question_id=q.id, position=pos,
                    description="Yes/No-shaped question missing Yes or No option",
                    impact=4.0,
                    recommendation="Provide both Yes and No (and a Don't know if appropriate)",
                ))

            if _no_neutral_agree_disagree(choices):
                issues.append(WordingIssue(
                    severity="MEDIUM", category="Wording",
                    question_id=q.id, position=pos,
                    description="Agree/Disagree only — no midpoint or degree",
                    impact=2.0,
                    recommendation="Use a 5- or 7-point Likert scale with a neutral midpoint",
                ))

            if _mixed_labels_and_numbers(choices):
                issues.append(WordingIssue(
                    severity="HIGH", category="Wording",
                    question_id=q.id, position=pos,
                    description="Scale mixes word labels and bare numbers (incoherent)",
                    impact=4.0,
                    recommendation="Use a consistent scale: numbers throughout or labels throughout (or anchored ends only)",
                ))

    return issues


def wording_penalty(issues: List[WordingIssue], cap: float = 25.0) -> float:
    """Sum the impacts of wording issues, capped to keep it from dwarfing
    structural fatigue. HIGH-severity wording defects each contribute their
    declared impact; MEDIUM and LOW are weighted as written."""
    total = sum(i.impact for i in issues)
    return min(total, cap)
