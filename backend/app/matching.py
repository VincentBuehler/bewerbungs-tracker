"""Gleicht eine Stellenanzeige gegen das eigene Skill-Profil ab.

Ablauf in zwei Schritten:

1. Aus dem Anzeigentext werden mit Hilfe des kuratierten Vokabulars die
   *geforderten* Technologien extrahiert.
2. Diese Anforderungen werden gegen das eigene Skill-Profil gehalten.

Der Score ist damit "Anteil der geforderten Technologien, die ich mitbringe" –
und nicht "Anteil meiner Skills, der zufällig vorkommt".
"""

import re
from collections import Counter
from dataclasses import dataclass

from .vocabulary import TECH_VOCABULARY

#: Zeichen, die Teil eines Technologienamens sein können (C++, C#, .NET, Node.js).
#: Der Bindestrich fehlt bewusst: In deutschen Anzeigen stehen Begriffe ständig in
#: Komposita ("Java-Entwicklung", "Deutsch- und Englischkenntnisse"), und dort ist
#: der Begriff genauso gemeint wie allein stehend.
_TERM_CHARS = r"a-z0-9+#._/"

#: Wie oben, aber ohne Punkt – für die Prüfung *hinter* einem Treffer. Sonst würde
#: der Satzpunkt in "… mit Python." als Namensbestandteil gelesen und der Treffer
#: verworfen.
_TRAILING_CHARS = r"a-z0-9+#_/"


@dataclass(frozen=True)
class Requirement:
    canonical: str
    matched_term: str
    occurrences: int


def _term_pattern(term: str) -> re.Pattern[str]:
    """Baut ein Muster, das ``term`` nur als eigenständigen Begriff findet.

    Standard-Wortgrenzen (``\\b``) versagen bei Namen wie ``C++`` oder ``.NET``,
    weil ``+``, ``#`` und ``.`` selbst keine Wortzeichen sind.
    """
    escaped = re.escape(term.lower()).replace(r"\ ", r"[\s-]+")
    # ``s?`` fängt Pluralformen ab ("REST-APIs", "Microservices"), ohne dass
    # "Java" plötzlich in "JavaScript" trifft: dort folgt nach dem s ein
    # weiteres Wortzeichen, womit der Lookahead greift.
    # Ein Punkt direkt nach dem Treffer zählt nur dann als Namensbestandteil, wenn
    # danach noch ein Zeichen folgt ("Node.js") – ein Satzpunkt tut das nicht.
    return re.compile(
        rf"(?<![{_TERM_CHARS}]){escaped}s?(?![{_TRAILING_CHARS}])(?!\.[a-z0-9])",
        re.IGNORECASE,
    )


# Muster einmalig bauen – sie sind für alle Anfragen identisch.
_VOCAB_PATTERNS: dict[str, list[tuple[str, re.Pattern[str]]]] = {
    canonical: [(variant, _term_pattern(variant)) for variant in [canonical, *aliases]]
    for canonical, aliases in TECH_VOCABULARY.items()
}


def extract_requirements(text: str) -> list[Requirement]:
    """Findet alle Vokabular-Begriffe, die im Text vorkommen."""
    if not text:
        return []

    lowered = text.lower()
    found: list[Requirement] = []

    for canonical, variants in _VOCAB_PATTERNS.items():
        total = 0
        best_term = canonical
        best_count = 0
        for variant, pattern in variants:
            count = len(pattern.findall(lowered))
            total += count
            if count > best_count:
                best_count = count
                best_term = variant
        if total:
            found.append(Requirement(canonical, best_term, total))

    found.sort(key=lambda r: (-r.occurrences, r.canonical.lower()))
    return found


def _skill_terms(skill) -> list[str]:
    terms = [skill.name]
    if skill.aliases:
        terms += [alias.strip() for alias in skill.aliases.split(",") if alias.strip()]
    return terms


def _normalize(value: str) -> str:
    return re.sub(r"[^a-z0-9+#.]", "", value.lower())


def match_job_description(text: str, skills) -> dict:
    """Vergleicht die Anforderungen einer Anzeige mit dem Skill-Profil."""
    requirements = extract_requirements(text)

    owned: dict[str, str] = {}
    for skill in skills:
        for term in _skill_terms(skill):
            owned[_normalize(term)] = skill.name

    matched = []
    missing = []
    for requirement in requirements:
        key = _normalize(requirement.canonical)
        if key in owned:
            matched.append(
                {
                    "skill": owned[key],
                    "category": None,
                    "matched_term": requirement.matched_term,
                    "occurrences": requirement.occurrences,
                }
            )
        else:
            missing.append(requirement.canonical)

    # Kategorie aus dem Profil nachtragen.
    by_name = {skill.name: skill.category for skill in skills}
    for entry in matched:
        entry["category"] = by_name.get(entry["skill"])

    score = round(len(matched) / len(requirements) * 100, 1) if requirements else 0.0

    return {
        "score": score,
        "matched": matched,
        "missing": missing,
        "unknown_terms": _frequent_unknown_terms(text, requirements),
    }


_STOPWORDS = {
    "und", "oder", "der", "die", "das", "den", "dem", "des", "ein", "eine", "einen",
    "einem", "einer", "für", "mit", "von", "zu", "im", "in", "an", "auf", "als",
    "bei", "aus", "ist", "sind", "wir", "sie", "du", "dich", "dir", "uns", "unser",
    "unsere", "unserem", "unseren", "sowie", "auch", "nicht", "aber", "wenn", "dass",
    "sich", "haben", "hast", "hat", "werden", "wird", "kannst", "können", "bringst",
    "deine", "deinen", "deiner", "dein", "erste", "gute", "guten", "neue", "neuen",
    "the", "and", "you", "your", "our", "with", "for", "are", "will", "have",
}


def _frequent_unknown_terms(text: str, requirements, limit: int = 8) -> list[str]:
    """Häufige Begriffe der Anzeige, die das Vokabular (noch) nicht kennt.

    Nützlich, um das Vokabular über die Zeit zu erweitern.
    """
    if not text:
        return []

    known = {req.canonical.lower() for req in requirements}
    for canonical, aliases in TECH_VOCABULARY.items():
        known.add(canonical.lower())
        known.update(alias.lower() for alias in aliases)

    words = re.findall(r"[A-Za-zÄÖÜäöüß][A-Za-zÄÖÜäöüß0-9+#.-]{3,}", text)
    counter = Counter(
        word for word in (w.lower() for w in words)
        if word not in _STOPWORDS and word not in known
    )
    return [word for word, count in counter.most_common(limit) if count > 1]
