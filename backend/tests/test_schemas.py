import pytest

from app.services.ollama_service import _extract_json
from app.schemas import ClassificationResult, ValidationResult


def test_extract_json_plain():
    assert _extract_json('{"a": 1}') == {"a": 1}


def test_extract_json_fenced():
    assert _extract_json('```json\n{"a": 2}\n```') == {"a": 2}


def test_extract_json_with_prose():
    assert _extract_json('Here is the result: {"a": 3} hope that helps') == {"a": 3}


def test_extract_json_missing():
    with pytest.raises(ValueError):
        _extract_json("no json here")


def test_classification_schema_valid():
    r = ClassificationResult(
        category="Professional", intent="Meeting request", priority="HIGH",
        urgency="Action required soon", sentiment="Neutral",
        requires_reply=True, requires_action=True, contains_deadline=False,
        confidence=0.9, reason="meeting",
    )
    assert r.priority == "HIGH"


def test_classification_schema_rejects_missing():
    with pytest.raises(Exception):
        ClassificationResult(category="X")


def test_validation_result_defaults():
    v = ValidationResult(valid=True)
    assert v.requires_review is True
