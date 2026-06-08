from unittest.mock import MagicMock

from src.agents.researcher import ResearchAgent


def _client_returning(query_to_results):
    client = MagicMock()
    client.search.side_effect = lambda query, max_results: {
        "results": query_to_results.get(query, [])
    }
    return client


def test_research_runs_one_search_per_subtask_and_maps_results():
    client = _client_returning(
        {
            "What is X?": [
                {"title": "About X", "url": "https://x.example", "content": "X is..."}
            ],
            "What is Y?": [
                {"title": "About Y", "url": "https://y.example", "content": "Y is..."}
            ],
        }
    )
    agent = ResearchAgent(client)

    results = agent.research(["What is X?", "What is Y?"])

    assert set(results.keys()) == {"What is X?", "What is Y?"}
    assert results["What is X?"][0].title == "About X"
    assert results["What is X?"][0].url == "https://x.example"
    assert results["What is Y?"][0].content == "Y is..."


def test_research_returns_empty_list_for_subtask_with_no_hits():
    client = _client_returning({})
    agent = ResearchAgent(client)

    results = agent.research(["Obscure question"])

    assert results == {"Obscure question": []}
