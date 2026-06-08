"""Searches the web for each sub-question, in parallel, via Tavily."""

from concurrent.futures import ThreadPoolExecutor, as_completed

from src.config import SEARCH_RESULTS_PER_SUBTASK
from src.types import SearchResult


class ResearchAgent:
    """Runs web searches for a batch of sub-questions concurrently."""

    def __init__(self, tavily_client):
        self.client = tavily_client

    def research(self, subtasks: list[str]) -> dict[str, list[SearchResult]]:
        results: dict[str, list[SearchResult]] = {}
        with ThreadPoolExecutor(max_workers=max(len(subtasks), 1)) as pool:
            future_to_subtask = {
                pool.submit(self._search, subtask): subtask for subtask in subtasks
            }
            for future in as_completed(future_to_subtask):
                subtask = future_to_subtask[future]
                results[subtask] = future.result()
        return results

    def _search(self, query: str) -> list[SearchResult]:
        response = self.client.search(
            query=query, max_results=SEARCH_RESULTS_PER_SUBTASK
        )
        return [
            SearchResult(
                title=item.get("title", ""),
                url=item.get("url", ""),
                content=item.get("content", ""),
            )
            for item in response.get("results", [])
        ]
