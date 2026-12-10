"""TC-01/TC-02: rubric score recorded; determinism: same input -> same score."""
from scorer import score


def test_score_shape():
    rubric = {
        "max_total": 20,
        "criteria": {
            "relevance": {"weight": 0.3, "max": 5},
            "accuracy": {"weight": 0.4, "max": 5},
            "conciseness": {"weight": 0.2, "max": 5},
            "format_compliance": {"weight": 0.1, "max": 5},
        },
    }
    sc = score("some output", "prompt-a", "hello", rubric)
    assert set(sc.criteria) == {"relevance", "accuracy", "conciseness", "format_compliance"}
    assert all(0 <= v <= 5 for v in sc.criteria.values())
    assert sc.max_total == 20


def test_determinism():
    rubric = {
        "max_total": 20,
        "criteria": {
            "relevance": {"weight": 0.3, "max": 5},
            "accuracy": {"weight": 0.4, "max": 5},
            "conciseness": {"weight": 0.2, "max": 5},
            "format_compliance": {"weight": 0.1, "max": 5},
        },
    }
    s1 = score("output", "prompt-a", "input", rubric)
    s2 = score("output", "prompt-a", "input", rubric)
    assert s1.total == s2.total
    assert s1.criteria == s2.criteria


def test_null_output_zero():
    rubric = {
        "max_total": 20,
        "criteria": {
            "relevance": {"weight": 0.3, "max": 5},
            "accuracy": {"weight": 0.4, "max": 5},
            "conciseness": {"weight": 0.2, "max": 5},
            "format_compliance": {"weight": 0.1, "max": 5},
        },
    }
    sc = score(None, "prompt-a", "input", rubric)
    assert sc.total == 0.0
    assert all(v == 0 for v in sc.criteria.values())
