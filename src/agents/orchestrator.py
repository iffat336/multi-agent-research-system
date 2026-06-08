"""Breaks a broad research topic into a small set of focused sub-questions
that the Research Agent can investigate independently and in parallel."""

from src.config import MAX_SUBTASKS

PLAN_PROMPT = """You are a research orchestrator. Your job is to break a broad \
topic into a small number of focused, independent sub-questions that, taken \
together, would let someone write an accurate, well-rounded report on the topic.

Topic: "{topic}"
{memory_section}
Rules:
- Produce at most {max_subtasks} sub-questions.
- Each sub-question must be answerable via web search and independent of the others.
- Avoid overlap between sub-questions.
- Output ONLY the sub-questions, one per line, with no numbering or extra text.
"""

MEMORY_SECTION_TEMPLATE = """
Relevant context from earlier research sessions (use it to avoid repeating \
ground already covered, or to go deeper this time):
{memory_context}
"""


class Orchestrator:
    """Plans the research by decomposing a topic into sub-questions."""

    def __init__(self, llm):
        self.llm = llm

    def plan(self, topic: str, memory_context: str = "") -> list[str]:
        memory_section = (
            MEMORY_SECTION_TEMPLATE.format(memory_context=memory_context)
            if memory_context
            else ""
        )
        prompt = PLAN_PROMPT.format(
            topic=topic, max_subtasks=MAX_SUBTASKS, memory_section=memory_section
        )
        response = self.llm.invoke(prompt)
        subtasks = self._parse_subtasks(response.content)
        return subtasks[:MAX_SUBTASKS] or [topic]

    @staticmethod
    def _parse_subtasks(raw_text: str) -> list[str]:
        lines = [line.strip(" -*\t") for line in raw_text.strip().splitlines()]
        return [line for line in lines if line]
