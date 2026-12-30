import pytest

from src.matcher.taxonomy.normalizer import extract_skills


def skills(text: str) -> list[str]:
    return extract_skills(text)["canonical_skills"]


@pytest.mark.parametrize(
    "text, expected",
    [
        ("NodeJS, Vue 3, C++, sklearn", ["cpp", "nodejs", "scikit-learn", "vue"]),
        ("Node.js, Vue.js, C++, scikit-learn", ["cpp", "nodejs", "scikit-learn", "vue"]),
        ("C#, .NET, ASP.NET", ["csharp", "dotnet"]),
        ("I know C++. Also C#. And Node.js.", ["cpp", "csharp", "nodejs"]),
        ("(C/C++) | CI/CD", ["c", "ci-cd", "cpp"]),
        ("Languages: Python, R, Go, C", ["c", "go", "python", "r"]),
        ("Programming in R and Go developer work", ["go", "r"]),
        ("Skills:\n- Go\n- Rust\n• Excel", ["excel", "go", "rust"]),
        ("Go (3 yrs), C (advanced)", ["c", "go"]),
        ("React Native", ["react-native"]),
        ("Java and JavaScript", ["java", "javascript"]),
        ("MySQL, PostgreSQL", ["mysql", "postgresql"]),
        ("machine\nlearning and AI", ["artificial-intelligence", "machine-learning"]),
    ],
)
def test_matches(text: str, expected: list[str]) -> None:
    assert skills(text) == expected


@pytest.mark.parametrize(
    "text",
    [
        "Google Sheets & good leadership",
        "Go-getter who will go above and beyond",
        "Go to market strategy",
        "R&D lead, C-level reporting",
        "John R. Smith",
        "Ran A/B/C testing",
        "I excel at teamwork and react quickly",
        "Aiden sent an email about maintenance",
        "Poured 5 ml, then took a rest",
        "Objective: spark joy with swift delivery",
    ],
)
def test_false_positive_traps(text: str) -> None:
    found = set(skills(text))
    assert found <= {"google-sheets"}


@pytest.mark.parametrize("text", ["", "   \n\t "])
def test_empty(text: str) -> None:
    assert extract_skills(text) == {"canonical_skills": [], "matched_aliases": []}


def test_duplicates_and_raw_aliases() -> None:
    result = extract_skills("sklearn, Python, python3, sklearn, Python")
    assert result == {
        "canonical_skills": ["python", "scikit-learn"],
        "matched_aliases": ["Python", "python3", "sklearn"],
    }


def test_messy_resume() -> None:
    text = "SKILLS;;  PYTHON/sql|Docker , k8s\t(AWS)...\nLoves React, golang"
    assert skills(text) == ["aws", "docker", "go", "kubernetes", "python", "react", "sql"]
