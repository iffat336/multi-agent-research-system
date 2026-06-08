from unittest.mock import MagicMock

from src.agents.orchestrator import Orchestrator


def _llm_returning(text):
    llm = MagicMock()
    llm.invoke.return_value = MagicMock(content=text)
    return llm


def test_plan_parses_one_subtask_per_line():
    llm = _llm_returning(
        "What is the current adoption rate of remote work?\n"
        "- How has remote work affected city housing demand?\n"
        "* What policies are cities adopting in response?\n"
    )
    orchestrator = Orchestrator(llm)

    subtasks = orchestrator.plan("Remote work and housing markets")

    assert subtasks == [
        "What is the current adoption rate of remote work?",
        "How has remote work affected city housing demand?",
        "What policies are cities adopting in response?",
    ]


def test_plan_falls_back_to_topic_when_llm_returns_nothing():
    llm = _llm_returning("   \n  ")
    orchestrator = Orchestrator(llm)

    subtasks = orchestrator.plan("Quantum computing")

    assert subtasks == ["Quantum computing"]


def test_plan_truncates_to_max_subtasks(monkeypatch):
    monkeypatch.setattr("src.agents.orchestrator.MAX_SUBTASKS", 2)
    llm = _llm_returning("one\ntwo\nthree\nfour")
    orchestrator = Orchestrator(llm)

    subtasks = orchestrator.plan("Some topic")

    assert subtasks == ["one", "two"]
