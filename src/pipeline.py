"""Builds the fully-wired pipeline: real Claude / Tavily / Mem0 clients,
the four agents, and the compiled LangGraph graph — one call away from
`pipeline.run("some topic")`."""

from dataclasses import dataclass

from langchain_anthropic import ChatAnthropic
from tavily import TavilyClient

from src.agents.analyst import AnalystAgent
from src.agents.fact_checker import FactCheckerAgent
from src.agents.orchestrator import Orchestrator
from src.agents.researcher import ResearchAgent
from src.config import ANTHROPIC_API_KEY, CLAUDE_MODEL, MEM0_API_KEY, TAVILY_API_KEY
from src.graph import build_graph
from src.memory import ResearchMemory
from src.types import VerifiedClaim


@dataclass
class ResearchReport:
    topic: str
    subtasks: list[str]
    verified_claims: list[VerifiedClaim]
    report: str


class ResearchPipeline:
    """High-level facade: give it a topic, get back a fact-checked report."""

    def __init__(self, graph):
        self._graph = graph

    def run(self, topic: str) -> ResearchReport:
        result = self._graph.invoke({"topic": topic})
        return ResearchReport(
            topic=topic,
            subtasks=result["subtasks"],
            verified_claims=result["verified_claims"],
            report=result["report"],
        )


def build_pipeline() -> ResearchPipeline:
    llm = ChatAnthropic(model=CLAUDE_MODEL, anthropic_api_key=ANTHROPIC_API_KEY)
    tavily_client = TavilyClient(api_key=TAVILY_API_KEY)
    memory = ResearchMemory(_build_mem0_client())

    graph = build_graph(
        orchestrator=Orchestrator(llm),
        researcher=ResearchAgent(tavily_client),
        analyst=AnalystAgent(llm),
        fact_checker=FactCheckerAgent(llm),
        memory=memory,
    )
    return ResearchPipeline(graph)


def _build_mem0_client():
    if not MEM0_API_KEY:
        return None
    from mem0 import MemoryClient

    return MemoryClient(api_key=MEM0_API_KEY)
