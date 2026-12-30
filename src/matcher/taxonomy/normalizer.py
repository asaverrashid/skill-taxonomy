"""Extract canonical skills from resume or job description text."""

from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

from pydantic import BaseModel, ConfigDict

DATA_DIR = Path(__file__).resolve().parents[3] / "data"

# Token boundaries. A "." only blocks a match when it joins two tokens
# ("Node.js"), so a sentence-ending period ("I know C++.") still matches.
LEFT = r"(?<![A-Za-z0-9_+#.])"
RIGHT = r"(?![A-Za-z0-9_+#]|\.[A-Za-z0-9_])"

# Aliases that are also ordinary words or letters must look like a list item
# or sit next to a programming cue.
STRICT_BEFORE = (
    r"(?:(?:^|[,;:/|(\[•·])[ \t]*(?:[-*][ \t]+)?"
    r"|\b(?:and|or|in|using|with)[ \t]+)"
)
STRICT_AFTER = (
    r"(?=[ \t]*(?:$|[,;/|()\]•·])"
    r"|\.(?:[ \t]*$)"
    r"|[ \t]+(?:and|or|programming|language|developer)\b)"
)


class Alias(BaseModel):
    """One compiled alias and the canonical skill it maps to."""

    model_config = ConfigDict(frozen=True)

    canonical: str
    pattern: re.Pattern[str]


class Extraction(BaseModel):
    """Result of scanning one document."""

    canonical_skills: list[str]
    matched_aliases: list[str]


def _compile(alias: str, strict: set[str], cased: set[str]) -> re.Pattern[str]:
    exact = {a.lower(): a for a in strict | cased}.get(alias.lower())
    body = r"\s+".join(re.escape(part) for part in (exact or alias).split())
    flags = re.MULTILINE if exact else re.MULTILINE | re.IGNORECASE
    if exact in strict:
        # (?<!\b[ABD]/) stops "A/B/C testing" from reading as the C language.
        regex = rf"{STRICT_BEFORE}(?<!\b[ABD]/)({body}){STRICT_AFTER}"
    else:
        regex = rf"{LEFT}({body}){RIGHT}"
    return re.compile(regex, flags)


@lru_cache(maxsize=1)
def load_aliases() -> tuple[Alias, ...]:
    """Load and compile the taxonomy once per process."""
    taxonomy: dict[str, list[str]] = json.loads(
        (DATA_DIR / "taxonomy.json").read_text(encoding="utf-8")
    )
    rules: dict[str, list[str]] = json.loads(
        (DATA_DIR / "matching_rules.json").read_text(encoding="utf-8")
    )
    strict = set(rules["strict_aliases"])
    cased = set(rules["case_sensitive_aliases"])
    return tuple(
        Alias(canonical=name, pattern=_compile(alias, strict, cased))
        for name, aliases in taxonomy.items()
        for alias in aliases
    )


def extract_skills(text: str) -> dict[str, list[str]]:
    """Return unique, sorted canonical skills and the raw text that matched."""
    hits = [
        (match.start(1), match.end(1), alias.canonical, match.group(1))
        for alias in load_aliases()
        for match in alias.pattern.finditer(text)
    ]
    # Longest match wins, so "React Native" does not also count as "React".
    hits.sort(key=lambda h: (h[0] - h[1], h[0]))
    taken: list[tuple[int, int]] = []
    skills: set[str] = set()
    raw: set[str] = set()
    for start, end, canonical, found in hits:
        if any(start < e and s < end for s, e in taken):
            continue
        taken.append((start, end))
        skills.add(canonical)
        raw.add(found)
    return Extraction(
        canonical_skills=sorted(skills), matched_aliases=sorted(raw)
    ).model_dump()
