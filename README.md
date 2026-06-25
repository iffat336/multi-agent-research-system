# Multi-Agent Research & Report System

A source-grounded research pipeline built with LangGraph. Four specialized AI
agents plan a research task, search the live web, extract factual claims,
verify those claims against their sources, and compile a Markdown report.

The project is designed to demonstrate explicit multi-agent orchestration,
parallel web research, claim-level verification, confidence-based filtering,
and optional long-term memory.

## Contents

- [Key features](#key-features)
- [Architecture](#architecture)
- [Agent responsibilities](#agent-responsibilities)
- [How a request is processed](#how-a-request-is-processed)
- [Project structure](#project-structure)
- [Requirements](#requirements)
- [Installation](#installation)
- [Configuration](#configuration)
- [Usage](#usage)
- [Programmatic API](#programmatic-api)
- [Output format](#output-format)
- [Testing](#testing)
- [Design decisions](#design-decisions)
- [Troubleshooting](#troubleshooting)
- [Security and cost notes](#security-and-cost-notes)

## Key features

- **Four focused agents:** planning, research, analysis, and fact-checking are
  handled separately.
- **Live web research:** Tavily supplies current web search results for each
  research sub-question.
- **Parallel retrieval:** independent sub-questions are searched concurrently.
- **Claim-level verification:** every candidate claim receives a verdict,
  confidence score, and explanatory note.
- **Transparent filtering:** low-confidence claims are excluded from the main
  findings and listed separately.
- **Optional long-term memory:** Mem0 can recall relevant context from earlier
  sessions and save completed reports.
- **Testable architecture:** the graph and agents accept injected clients,
  allowing tests to run with mocks instead of paid API calls.

## Architecture

```text
Research topic
     |
     v
+--------------------+
| Orchestrator Agent |
| topic -> subtasks  |
+--------------------+
     |
     v
+--------------------+
| Research Agent     |
| Tavily web search  |
| runs in parallel   |
+--------------------+
     |
     v
+--------------------+
| Analyst Agent      |
| sources -> claims  |
+--------------------+
     |
     v
+--------------------+
| Fact-Checker Agent |
| verdict + score    |
+--------------------+
     |
     v
+--------------------+
| Report Compiler    |
| filter + Markdown  |
+--------------------+
     |
     v
Fact-checked research report
```

The workflow is implemented as a LangGraph `StateGraph` in
[`src/graph.py`](src/graph.py):

```text
plan -> research -> analyze -> fact_check -> compile_report -> END
```

A shared `ResearchState` carries the topic, subtasks, search results, candidate
claims, verified claims, memory context, and final report between graph nodes.

## Agent responsibilities

| Component | File | Responsibility |
|---|---|---|
| Orchestrator | `src/agents/orchestrator.py` | Breaks a broad topic into focused, non-overlapping research questions. It can use recalled memory when planning. |
| Research Agent | `src/agents/researcher.py` | Searches Tavily for each subtask and returns source material. Independent searches run concurrently. |
| Analyst Agent | `src/agents/analyst.py` | Converts search results into short, standalone factual claims tied to a subtask. |
| Fact-Checker Agent | `src/agents/fact_checker.py` | Rechecks each claim against the original search results and assigns a verdict, confidence score, and note. |
| Research Memory | `src/memory.py` | Wraps Mem0 recall and save operations. It becomes a no-op when no Mem0 API key is configured. |
| Graph | `src/graph.py` | Defines the pipeline order and compiles the final Markdown report. |
| Pipeline facade | `src/pipeline.py` | Creates real service clients, wires the agents together, and exposes `ResearchPipeline.run()`. |

## How a request is processed

1. The CLI loads environment variables and builds the pipeline.
2. The Orchestrator recalls relevant prior research when Mem0 is enabled.
3. The Orchestrator creates up to `MAX_SUBTASKS` research questions.
4. The Research Agent searches the web for each question.
5. The Analyst extracts candidate factual claims from the retrieved sources.
6. The Fact-Checker evaluates every claim against its source material.
7. Claims meeting `MIN_CLAIM_CONFIDENCE` are placed in the main report.
8. Lower-confidence claims are displayed in an excluded-claims section.
9. The completed report is saved to Mem0 when memory is enabled.

## Project structure

```text
multi-agent-research-system/
|-- main.py
|-- requirements.txt
|-- .env.example
|-- src/
|   |-- config.py
|   |-- graph.py
|   |-- memory.py
|   |-- pipeline.py
|   |-- types.py
|   `-- agents/
|       |-- orchestrator.py
|       |-- researcher.py
|       |-- analyst.py
|       `-- fact_checker.py
`-- tests/
    |-- conftest.py
    |-- test_orchestrator.py
    |-- test_researcher.py
    `-- test_fact_checker.py
```

## Requirements

- Python 3.10 or newer
- An Anthropic API key
- A Tavily API key
- Optional: a Mem0 API key for cross-session memory

## Installation

```bash
git clone https://github.com/iffat336/multi-agent-research-system.git
cd multi-agent-research-system

python -m venv .venv
```

Activate the environment:

```powershell
# Windows PowerShell
.\.venv\Scripts\Activate.ps1
```

```bash
# macOS or Linux
source .venv/bin/activate
```

Install the dependencies:

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Create the local environment file:

```powershell
# Windows PowerShell
Copy-Item .env.example .env
```

```bash
# macOS or Linux
cp .env.example .env
```

## Configuration

Edit `.env`:

```dotenv
ANTHROPIC_API_KEY=your_anthropic_api_key
CLAUDE_MODEL=claude-sonnet-4-5

TAVILY_API_KEY=your_tavily_api_key

# Optional. Leave blank to disable long-term memory.
MEM0_API_KEY=

MAX_SUBTASKS=4
SEARCH_RESULTS_PER_SUBTASK=5
MIN_CLAIM_CONFIDENCE=0.6
```

| Variable | Required | Default | Description |
|---|---:|---|---|
| `ANTHROPIC_API_KEY` | Yes | None | Authenticates Claude requests used by the planning, analysis, and verification agents. |
| `TAVILY_API_KEY` | Yes | None | Authenticates live web searches. |
| `CLAUDE_MODEL` | No | `claude-sonnet-4-5` | Anthropic model passed to `ChatAnthropic`. |
| `MEM0_API_KEY` | No | Blank | Enables long-term recall and report storage. |
| `MAX_SUBTASKS` | No | `4` | Maximum number of questions created by the Orchestrator. |
| `SEARCH_RESULTS_PER_SUBTASK` | No | `5` | Number of Tavily results requested for each subtask. |
| `MIN_CLAIM_CONFIDENCE` | No | `0.6` | Minimum verification score required for a claim to appear in the main report. |

The application intentionally fails early when required keys are missing. This
makes configuration problems visible before a paid research run begins.

## Usage

Run the CLI with a quoted research topic:

```bash
python main.py "The economic impact of remote work on city housing markets"
```

Other examples:

```bash
python main.py "How precision agriculture affects water use and crop yield"
python main.py "Recent approaches to explainable AI in medical diagnosis"
python main.py "Benefits and risks of synthetic data for machine learning"
```

The terminal renders the generated report as Markdown using Rich.

## Programmatic API

The high-level API returns both structured data and a rendered report:

```python
from dotenv import load_dotenv

load_dotenv()

from src.pipeline import build_pipeline

pipeline = build_pipeline()
result = pipeline.run("Recent advances in climate-resilient wheat breeding")

print(result.topic)
print(result.subtasks)
print(result.verified_claims)
print(result.report)
```

`ResearchReport` contains:

- `topic`: the original research request
- `subtasks`: questions generated by the Orchestrator
- `verified_claims`: structured fact-checking results
- `report`: the final Markdown document

## Output format

The report groups accepted claims by sub-question:

```markdown
# Research Report: Example topic

## First research question
- Supported claim (confidence: 0.91)

## Second research question
- Supported claim (confidence: 0.84)

## Claims excluded by the fact-checker
- ~~Unsupported or uncertain claim~~ - verdict: uncertain (0.42). Explanation.
```

The confidence threshold is configurable. The excluded section keeps the
verification process visible instead of silently hiding rejected findings.

## Testing

Run the test suite:

```bash
pytest
```

The tests mock external LLM and search clients, so they do not require real API
calls or consume API credits. They cover agent parsing, subtask limits,
research behavior, and fact-checker output handling.

## Design decisions

### Why use separate agents?

Planning, retrieval, synthesis, and verification place different demands on a
model. Separating them makes each prompt narrower, makes failures easier to
diagnose, and prevents verification from becoming an afterthought in the same
prompt that generated the claim.

### Why use LangGraph?

The pipeline has a fixed, inspectable sequence and explicit shared state.
LangGraph makes that flow easy to test and extend. Possible additions include
human approval, report revision, retry branches, or source-quality scoring.

### Why search in parallel?

The generated subtasks are intended to be independent. Searching them
concurrently reduces total latency compared with waiting for each search to
finish sequentially.

### Why keep rejected claims?

Displaying rejected claims makes the system's uncertainty auditable. A reader
can see what was considered, why it was excluded, and how the confidence
threshold affected the final report.

### Why is memory optional?

The core research workflow should require only the LLM and search services.
Mem0 improves continuity across runs, but disabling it does not change the
graph or prevent reports from being generated.

## Troubleshooting

### Missing environment variable

If import fails with `KeyError: 'ANTHROPIC_API_KEY'` or
`KeyError: 'TAVILY_API_KEY'`, confirm that `.env` exists in the repository root
and contains both values.

### Empty or weak reports

- Make the topic more specific.
- Increase `SEARCH_RESULTS_PER_SUBTASK`.
- Review the fact-checker's excluded claims.
- Lower `MIN_CLAIM_CONFIDENCE` cautiously if the threshold is too strict.

### Memory is not working

Confirm that `MEM0_API_KEY` is populated. With a blank key, memory is disabled
by design and the rest of the pipeline continues normally.

### Tests try to use real services

Run tests from the repository root so `tests/conftest.py` is discovered and
the provided mocks and dummy environment values are applied.

## Security and cost notes

- Never commit `.env` or API keys.
- Apply spending limits in Anthropic, Tavily, and Mem0 dashboards.
- Search and LLM usage increases with both `MAX_SUBTASKS` and
  `SEARCH_RESULTS_PER_SUBTASK`.
- Treat generated reports as research assistance, not as a substitute for
  professional or primary-source review in high-stakes domains.

## License

No license file is currently included. Add a license before redistributing or
accepting external contributions.
