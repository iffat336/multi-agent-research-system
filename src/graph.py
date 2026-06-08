"""Wires the four agents into a LangGraph pipeline:

    plan -> research -> analyze -> fact_check -> compile_report

Each node reads/writes a shared `ResearchState` dict so the graph stays a thin
orchestration layer — all the actual reasoning lives in the agent classes.
"""

from langgraph.graph import END, StateGraph

from src.agents.analyst import AnalystAgent
from src.agents.fact_checker import FactCheckerAgent
from src.agents.orchestrator import Orchestrator
from src.agents.researcher import ResearchAgent
from src.config import MIN_CLAIM_CONFIDENCE
from src.memory import ResearchMemory
from src.types import Claim, ResearchState, VerifiedClaim


def build_graph(
    orchestrator: Orchestrator,
    researcher: ResearchAgent,
    analyst: AnalystAgent,
    fact_checker: FactCheckerAgent,
    memory: ResearchMemory,
):
    graph = StateGraph(ResearchState)

    graph.add_node("plan", _make_plan_node(orchestrator, memory))
    graph.add_node("research", _make_research_node(researcher))
    graph.add_node("analyze", _make_analyze_node(analyst))
    graph.add_node("fact_check", _make_fact_check_node(fact_checker))
    graph.add_node("compile_report", _make_compile_report_node(memory))

    graph.set_entry_point("plan")
    graph.add_edge("plan", "research")
    graph.add_edge("research", "analyze")
    graph.add_edge("analyze", "fact_check")
    graph.add_edge("fact_check", "compile_report")
    graph.add_edge("compile_report", END)

    return graph.compile()


def _make_plan_node(orchestrator: Orchestrator, memory: ResearchMemory):
    def plan(state: ResearchState) -> ResearchState:
        topic = state["topic"]
        memory_context = memory.recall(topic)
        subtasks = orchestrator.plan(topic, memory_context=memory_context)
        return {"subtasks": subtasks, "memory_context": memory_context}

    return plan


def _make_research_node(researcher: ResearchAgent):
    def research(state: ResearchState) -> ResearchState:
        results = researcher.research(state["subtasks"])
        return {"research_results": results}

    return research


def _make_analyze_node(analyst: AnalystAgent):
    def analyze(state: ResearchState) -> ResearchState:
        insights: dict[str, str] = {}
        claims: list[Claim] = []
        for subtask, results in state["research_results"].items():
            subtask_claims = analyst.analyze(subtask, results)
            claims.extend(subtask_claims)
            insights[subtask] = "\n".join(c.text for c in subtask_claims)
        return {"insights": insights, "claims": claims}

    return analyze


def _make_fact_check_node(fact_checker: FactCheckerAgent):
    def fact_check(state: ResearchState) -> ResearchState:
        research_results = state["research_results"]
        verified: list[VerifiedClaim] = [
            fact_checker.verify(claim, research_results.get(claim.subtask, []))
            for claim in state["claims"]
        ]
        return {"verified_claims": verified}

    return fact_check


def _make_compile_report_node(memory: ResearchMemory):
    def compile_report(state: ResearchState) -> ResearchState:
        report = _render_report(state)
        memory.save(state["topic"], report)
        return {"report": report}

    return compile_report


def _render_report(state: ResearchState) -> str:
    topic = state["topic"]
    subtasks = state["subtasks"]
    verified_claims = state["verified_claims"]

    lines = [f"# Research Report: {topic}", ""]

    accepted = [c for c in verified_claims if c.confidence >= MIN_CLAIM_CONFIDENCE]
    dropped = [c for c in verified_claims if c.confidence < MIN_CLAIM_CONFIDENCE]

    for subtask in subtasks:
        lines.append(f"## {subtask}")
        subtask_claims = [c for c in accepted if c.subtask == subtask]
        if not subtask_claims:
            lines.append("_No fact-checked findings for this question._")
        for claim in subtask_claims:
            lines.append(f"- {claim.text} (confidence: {claim.confidence:.2f})")
        lines.append("")

    if dropped:
        lines.append("## Claims excluded by the fact-checker")
        lines.append(
            f"_{len(dropped)} claim(s) fell below the "
            f"{MIN_CLAIM_CONFIDENCE:.2f} confidence threshold and were left out "
            "of the report above:_"
        )
        for claim in dropped:
            lines.append(
                f"- ~~{claim.text}~~ — verdict: {claim.verdict} "
                f"({claim.confidence:.2f}). {claim.note}"
            )
        lines.append("")

    return "\n".join(lines)
