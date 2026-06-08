from unittest.mock import MagicMock

from src.agents.fact_checker import FactCheckerAgent
from src.types import Claim, SearchResult

SOURCES = [SearchResult(title="Source A", url="https://a.example", content="Some text")]


def _llm_returning(text):
    llm = MagicMock()
    llm.invoke.return_value = MagicMock(content=text)
    return llm


def test_verify_parses_well_formed_json_verdict():
    llm = _llm_returning(
        '{"verdict": "supported", "confidence": 0.92, "note": "Matches source A directly."}'
    )
    checker = FactCheckerAgent(llm)

    result = checker.verify(Claim(subtask="Q1", text="Claim text"), SOURCES)

    assert result.verdict == "supported"
    assert result.confidence == 0.92
    assert result.note == "Matches source A directly."
    assert result.subtask == "Q1"
    assert result.text == "Claim text"


def test_verify_handles_verdict_wrapped_in_extra_text():
    llm = _llm_returning(
        'Sure, here is my assessment:\n{"verdict": "unsupported", "confidence": 0.2, '
        '"note": "No source mentions this."}\nLet me know if you need more detail.'
    )
    checker = FactCheckerAgent(llm)

    result = checker.verify(Claim(subtask="Q1", text="Claim text"), SOURCES)

    assert result.verdict == "unsupported"
    assert result.confidence == 0.2


def test_verify_falls_back_to_uncertain_on_unparseable_response():
    llm = _llm_returning("I cannot determine this.")
    checker = FactCheckerAgent(llm)

    result = checker.verify(Claim(subtask="Q1", text="Claim text"), SOURCES)

    assert result.verdict == "uncertain"
    assert result.confidence == 0.0


def test_verify_clamps_confidence_and_normalizes_unknown_verdict():
    llm = _llm_returning('{"verdict": "maybe", "confidence": 5, "note": "weird"}')
    checker = FactCheckerAgent(llm)

    result = checker.verify(Claim(subtask="Q1", text="Claim text"), SOURCES)

    assert result.verdict == "uncertain"
    assert result.confidence == 1.0
