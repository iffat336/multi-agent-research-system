"""Cross-checks each claim the Analyst produced against the original sources
and assigns it a confidence score and verdict before it can reach the report."""

import json
import re

from src.types import Claim, SearchResult, VerifiedClaim

FACT_CHECK_PROMPT = """You are a meticulous fact-checker. Decide whether the \
claim below is actually supported by the sources provided.

Claim: "{claim}"

Sources:
{sources}

Respond with ONLY a single JSON object, no other text, in this exact shape:
{{"verdict": "supported" | "unsupported" | "uncertain", \
"confidence": <number between 0 and 1>, "note": "<one short sentence why>"}}
"""

_JSON_OBJECT_RE = re.compile(r"\{.*\}", re.DOTALL)


class FactCheckerAgent:
    """Verifies each claim against its sources before it is allowed in the report."""

    def __init__(self, llm):
        self.llm = llm

    def verify(
        self, claim: Claim, sources: list[SearchResult]
    ) -> VerifiedClaim:
        prompt = FACT_CHECK_PROMPT.format(
            claim=claim.text, sources=self._format_sources(sources)
        )
        response = self.llm.invoke(prompt)
        verdict, confidence, note = self._parse_verdict(response.content)
        return VerifiedClaim(
            subtask=claim.subtask,
            text=claim.text,
            confidence=confidence,
            verdict=verdict,
            note=note,
        )

    @staticmethod
    def _format_sources(results: list[SearchResult]) -> str:
        return "\n\n".join(
            f"[{i}] {r.title}\nURL: {r.url}\n{r.content}"
            for i, r in enumerate(results, start=1)
        )

    @staticmethod
    def _parse_verdict(raw_text: str) -> tuple[str, float, str]:
        match = _JSON_OBJECT_RE.search(raw_text)
        if not match:
            return "uncertain", 0.0, "Could not parse fact-checker response."
        try:
            data = json.loads(match.group(0))
            verdict = str(data.get("verdict", "uncertain")).lower()
            confidence = float(data.get("confidence", 0.0))
            note = str(data.get("note", ""))
            if verdict not in {"supported", "unsupported", "uncertain"}:
                verdict = "uncertain"
            confidence = max(0.0, min(1.0, confidence))
            return verdict, confidence, note
        except (ValueError, TypeError, json.JSONDecodeError):
            return "uncertain", 0.0, "Could not parse fact-checker response."
