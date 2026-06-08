import os

ANTHROPIC_API_KEY = os.environ["ANTHROPIC_API_KEY"]
TAVILY_API_KEY = os.environ["TAVILY_API_KEY"]

# Optional — the system runs without long-term memory if this is blank.
MEM0_API_KEY = os.environ.get("MEM0_API_KEY", "").strip()

CLAUDE_MODEL = os.getenv("CLAUDE_MODEL", "claude-sonnet-4-5")

MAX_SUBTASKS = int(os.getenv("MAX_SUBTASKS", "4"))
SEARCH_RESULTS_PER_SUBTASK = int(os.getenv("SEARCH_RESULTS_PER_SUBTASK", "5"))

# A fact-checker verdict below this score gets dropped from the final report.
MIN_CLAIM_CONFIDENCE = float(os.getenv("MIN_CLAIM_CONFIDENCE", "0.6"))
