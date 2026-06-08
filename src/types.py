from dataclasses import dataclass, field
from typing import TypedDict


@dataclass
class SearchResult:
    title: str
    url: str
    content: str


@dataclass
class Claim:
    subtask: str
    text: str


@dataclass
class VerifiedClaim:
    subtask: str
    text: str
    confidence: float
    verdict: str  # "supported" | "unsupported" | "uncertain"
    note: str = ""


class ResearchState(TypedDict, total=False):
    topic: str
    subtasks: list[str]
    research_results: dict[str, list[SearchResult]]
    insights: dict[str, str]
    claims: list[Claim]
    verified_claims: list[VerifiedClaim]
    memory_context: str
    report: str
