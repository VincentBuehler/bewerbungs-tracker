from dataclasses import dataclass

from app.matching import extract_requirements, match_job_description


@dataclass
class FakeSkill:
    name: str
    category: str | None = None
    aliases: str | None = None


def canonicals(text):
    return {r.canonical for r in extract_requirements(text)}


def test_finds_plain_terms():
    assert {"Python", "Docker"} <= canonicals("Erfahrung mit Python und Docker")


def test_java_in_javascript_is_not_a_false_positive():
    found = canonicals("Wir suchen JavaScript-Entwickler")
    assert "JavaScript" in found
    assert "Java" not in found


def test_symbol_heavy_names_are_found():
    found = canonicals("Kenntnisse in C++, C# und .NET sowie Node.js")
    assert {"C++", "C#", ".NET", "Node.js"} <= found


def test_plural_forms_are_found():
    assert "REST" in canonicals("Du baust REST-APIs")
    assert "Microservices" in canonicals("Erfahrung mit Microservices")


def test_german_compounds_are_found():
    found = canonicals("Gute Deutsch- und Englischkenntnisse, Java-Entwicklung")
    assert {"Deutsch", "Englisch", "Java"} <= found


def test_aliases_map_to_canonical_name():
    assert "Kubernetes" in canonicals("Wir betreiben k8s im Cluster")
    assert "JavaScript" in canonicals("Sehr gute JS-Kenntnisse")


def test_occurrences_are_counted():
    found = extract_requirements("Python, Python und nochmal Python. Dazu Docker.")
    counts = {r.canonical: r.occurrences for r in found}
    assert counts["Python"] == 3
    assert counts["Docker"] == 1


def test_empty_text_yields_no_requirements():
    assert extract_requirements("") == []


def test_score_is_share_of_covered_requirements():
    text = "Wir suchen Python, Docker, Kubernetes und Terraform."
    skills = [FakeSkill("Python"), FakeSkill("Docker")]
    result = match_job_description(text, skills)

    assert result["score"] == 50.0
    assert {m["skill"] for m in result["matched"]} == {"Python", "Docker"}
    assert set(result["missing"]) == {"Kubernetes", "Terraform"}


def test_score_is_zero_without_requirements():
    result = match_job_description("Wir sind ein nettes Team.", [FakeSkill("Python")])
    assert result["score"] == 0.0
    assert result["matched"] == []


def test_full_coverage_scores_hundred():
    result = match_job_description("Python und SQL", [FakeSkill("Python"), FakeSkill("SQL")])
    assert result["score"] == 100.0
    assert result["missing"] == []


def test_skill_aliases_are_respected():
    result = match_job_description("Wir nutzen Postgres", [FakeSkill("PostgreSQL", aliases="postgres, pg")])
    assert result["score"] == 100.0


def test_matched_entries_carry_category():
    result = match_job_description("Python", [FakeSkill("Python", category="Sprachen")])
    assert result["matched"][0]["category"] == "Sprachen"
