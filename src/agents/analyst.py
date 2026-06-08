"""Reads the raw search results for a sub-question and distills them into
a short set of concrete, checkable claims."""

from src.types import Claim, SearchResult

ANALYST_PROMPT = """You are a research analyst. Read the sources below about the \
sub-question and extract the key factual claims a report would need to state.

Sub-question: "{subtask}"

Sources:
{sources}

Rules:
- Output 3-6 short, standalone factual claims (one sentence each).
- Each claim must be directly supported by at least one source above.
- Do not add opinions, speculation, or anything not present in the sources.
- Output ONLY the claims, one per line, with no numbering or extra text.
"""


class AnalystAgent:
    """Extracts concrete, sourced claims from raw search results."""

    def __init__(self, llm):
        self.llm = llm

    def analyze(self, subtask: str, results: list[SearchResult]) -> list[Claim]:
        if not results:
            return []
        prompt = ANALYST_PROMPT.format(
            subtask=subtask, sources=self._format_sources(results)
        )
        response = self.llm.invoke(prompt)
        return [
            Claim(subtask=subtask, text=line)
            for line in self._parse_claims(response.content)
        ]

    @staticmethod
    def _format_sources(results: list[SearchResult]) -> str:
        return "\n\n".join(
            f"[{i}] {r.title}\nURL: {r.url}\n{r.content}"
            for i, r in enumerate(results, start=1)
        )

    @staticmethod
    def _parse_claims(raw_text: str) -> list[str]:
        lines = [line.strip(" -*\t") for line in raw_text.strip().splitlines()]
        return [line for line in lines if line]
