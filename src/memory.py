"""Thin wrapper around Mem0 so the system can recall earlier research sessions
and avoid re-covering the same ground. Memory is optional — if no Mem0 API key
is configured, every method becomes a no-op and the pipeline runs without it."""

DEFAULT_USER_ID = "researcher"


class ResearchMemory:
    """Stores and recalls past research sessions, keyed by user."""

    def __init__(self, client=None):
        self.client = client

    @property
    def enabled(self) -> bool:
        return self.client is not None

    def recall(self, topic: str, user_id: str = DEFAULT_USER_ID) -> str:
        if not self.enabled:
            return ""
        try:
            results = self.client.search(query=topic, user_id=user_id, limit=5)
        except Exception:
            return ""
        memories = results.get("results", results) if isinstance(results, dict) else results
        snippets = [m.get("memory", "") for m in memories if m.get("memory")]
        return "\n".join(f"- {s}" for s in snippets)

    def save(self, topic: str, report: str, user_id: str = DEFAULT_USER_ID) -> None:
        if not self.enabled:
            return
        try:
            self.client.add(
                [
                    {
                        "role": "user",
                        "content": f"Researched topic: {topic}",
                    },
                    {
                        "role": "assistant",
                        "content": f"Report summary: {report[:1000]}",
                    },
                ],
                user_id=user_id,
            )
        except Exception:
            pass
