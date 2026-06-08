# Multi-Agent Research & Report System

A team of four specialised AI agents that take a broad topic, research it on
the live web, fact-check every claim against its sources, and hand back a
structured, source-grounded report — fully autonomously.

> Ask it something like *"The economic impact of remote work on city housing
> markets"* and it plans the investigation, searches the web in parallel,
> distills the findings into claims, verifies each one against its sources, and
> writes the final report — dropping anything it can't actually back up.

## Table of contents

- [Why this project](#why-this-project)
- [How it works](#how-it-works)
- [Tech stack](#tech-stack)
- [Project structure](#project-structure)
- [Setup](#setup)
- [Usage](#usage)
- [Configuration](#configuration)
- [Testing](#testing)
- [Design choices, explained](#design-choices-explained)

## Why this project

Most "AI research assistant" demos stop at *"the LLM searched the web and
wrote an answer."* The problem: LLMs hallucinate, and a single agent juggling
planning, searching, summarising and writing tends to do all four tasks
averagely. This project splits that work across four agents that each do one
job well, and — critically — adds a dedicated **fact-checking** stage that
cross-references every claim against the sources it came from before it's
allowed into the final report. Claims that don't hold up are shown separately,
not silently included.

It's also a practical demonstration of **multi-agent orchestration with
LangGraph**, **parallel tool use**, and **long-term memory** (via Mem0) so the
system can build on what it has researched before.

## How it works

```
                    ┌───────────────┐
   topic  ────────► │ Orchestrator  │  breaks the topic into focused,
                    │    Agent      │  independent sub-questions
                    └───────┬───────┘
                            │  subtasks (parallel)
                            ▼
                    ┌───────────────┐
                    │   Research    │  searches the live web (Tavily)
                    │     Agent     │  for each sub-question concurrently
                    └───────┬───────┘
                            │  raw sources per sub-question
                            ▼
                    ┌───────────────┐
                    │   Analyst     │  distills sources into short,
                    │     Agent     │  standalone factual claims
                    └───────┬───────┘
                            │  candidate claims
                            ▼
                    ┌───────────────┐
                    │ Fact-Checker  │  re-checks each claim against its
                    │     Agent     │  sources → verdict + confidence score
                    └───────┬───────┘
                            │  verified claims (accepted / dropped)
                            ▼
                    ┌───────────────┐
                    │   Compile     │  assembles the final Markdown report,
                    │    Report     │  saves the session to long-term memory
                    └───────┬───────┘
                            ▼
                       final report
```

The whole flow is a [LangGraph](https://github.com/langchain-ai/langgraph)
`StateGraph` ([src/graph.py](src/graph.py)) — a directed graph where each node
is one agent's step and a shared `ResearchState` dict flows between them. This
makes the pipeline easy to extend (e.g. add a "draft revision" loop) without
rewriting the agents themselves.

### The four agents

| Agent | File | Job |
|---|---|---|
| **Orchestrator** | [src/agents/orchestrator.py](src/agents/orchestrator.py) | Breaks the topic into ≤ `MAX_SUBTASKS` independent, non-overlapping sub-questions. Also receives relevant memory from past sessions so it can go deeper instead of repeating ground already covered. |
| **Research Agent** | [src/agents/researcher.py](src/agents/researcher.py) | Searches the live web via Tavily for every sub-question **in parallel** (thread pool), so a 4-question plan takes roughly as long as 1. |
| **Analyst Agent** | [src/agents/analyst.py](src/agents/analyst.py) | Reads the raw search results for a sub-question and distills them into 3-6 short, standalone, sourced factual claims — no opinions, no speculation. |
| **Fact-Checker Agent** | [src/agents/fact_checker.py](src/agents/fact_checker.py) | Re-reads each claim against its original sources and returns a verdict (`supported` / `unsupported` / `uncertain`) plus a 0–1 confidence score and a one-line justification. |

### Long-term memory (Mem0)

[src/memory.py](src/memory.py) wraps [Mem0](https://mem0.ai) so the system can:
- **Recall** relevant snippets from earlier research sessions before planning a
  new one (so the Orchestrator can build on, rather than repeat, past work)
- **Save** a summary of each completed report for future recall

Memory is **optional** — if `MEM0_API_KEY` is left blank, `ResearchMemory`
becomes a no-op and the pipeline runs exactly the same, just without recall.

## Tech stack

| Layer | Choice | Why |
|---|---|---|
| Agent orchestration | [LangGraph](https://github.com/langchain-ai/langgraph) | Explicit, inspectable state graph instead of an opaque agent loop — you can see and extend exactly how data flows between agents |
| LLM | [Claude](https://www.anthropic.com/claude) (`claude-sonnet-4-5`) via `langchain-anthropic` | Strong instruction-following for the structured outputs every agent depends on (sub-question lists, claim lists, JSON verdicts) |
| Web search | [Tavily](https://tavily.com) | Search API purpose-built for LLM agents — returns clean, citation-ready content instead of raw HTML |
| Long-term memory | [Mem0](https://mem0.ai) | Drop-in memory layer so the system can recall and build on past research sessions |
| CLI / output | `argparse` + `rich` | Minimal, readable terminal output — no UI needed to demonstrate the pipeline |
| Testing | `pytest` + mocks | Validates parsing/branching logic for each agent without burning real API credits |

## Project structure

```
multi-agent-research-system/
├── main.py                      # CLI entry point
├── requirements.txt
├── .env.example
├── src/
│   ├── config.py                # central configuration, reads .env
│   ├── types.py                 # shared dataclasses + ResearchState
│   ├── memory.py                # Mem0 wrapper (optional long-term memory)
│   ├── pipeline.py              # builds real clients + wires the graph
│   ├── graph.py                 # LangGraph StateGraph: the agent pipeline
│   └── agents/
│       ├── orchestrator.py      # topic → sub-questions
│       ├── researcher.py        # sub-questions → web search results (parallel)
│       ├── analyst.py           # search results → factual claims
│       └── fact_checker.py      # claims → verdict + confidence score
└── tests/
    ├── conftest.py              # dummy env vars so tests run without real keys
    ├── test_orchestrator.py
    ├── test_researcher.py
    └── test_fact_checker.py
```

## Setup

1. **Clone and enter the project**
   ```bash
   git clone https://github.com/iffat336/multi-agent-research-system.git
   cd multi-agent-research-system
   ```

2. **Create a virtual environment and install dependencies**
   ```bash
   python -m venv .venv
   .venv\Scripts\activate          # Windows
   # source .venv/bin/activate     # macOS/Linux
   pip install -r requirements.txt
   ```

3. **Configure your API keys**
   ```bash
   copy .env.example .env          # Windows
   # cp .env.example .env          # macOS/Linux
   ```
   Then fill in:
   - `ANTHROPIC_API_KEY` — from [console.anthropic.com](https://console.anthropic.com)
   - `TAVILY_API_KEY` — from [tavily.com](https://tavily.com) (has a free tier)
   - `MEM0_API_KEY` — optional, from [mem0.ai](https://mem0.ai); leave blank to run without memory

## Usage

```bash
python main.py "The economic impact of remote work on city housing markets"
```

The system will:
1. Print the sub-questions the Orchestrator planned
2. Research each one in parallel
3. Print the final Markdown report — accepted claims grouped by sub-question,
   with a separate section listing anything the fact-checker rejected (and why)

## Configuration

All tunables live in [src/config.py](src/config.py) and are read from `.env`:

| Variable | Default | Purpose |
|---|---|---|
| `CLAUDE_MODEL` | `claude-sonnet-4-5` | Model used by all four agents |
| `MAX_SUBTASKS` | `4` | Upper bound on how many sub-questions the Orchestrator can produce |
| `SEARCH_RESULTS_PER_SUBTASK` | `5` | How many web results Tavily returns per sub-question |
| `MIN_CLAIM_CONFIDENCE` | `0.6` | Claims scoring below this are excluded from the main report and shown separately as "excluded" |
| `MEM0_API_KEY` | _(blank)_ | Leave blank to disable long-term memory entirely |

## Testing

```bash
pytest
```

Tests use `unittest.mock` to stub out the LLM and search clients, so they run
instantly and don't require real API keys (`tests/conftest.py` sets dummy
placeholders so `src/config.py` can still import cleanly).

## Design choices, explained

**Why split into four agents instead of one?**
A single "do everything" agent has to plan, search, summarise, and verify all
in one pass — and verification quality suffers when it's an afterthought in
the same prompt that generated the claim. Separating "write the claim" from
"check the claim" means the fact-checker has no incentive to rubber-stamp its
own work — it's reviewing someone else's output with fresh eyes (a fresh
prompt, focused only on verification).

**Why parallel search instead of sequential?**
Sub-questions are designed to be independent, so there's no reason to wait on
one search before starting the next. A `ThreadPoolExecutor` runs them
concurrently — a 4-sub-question plan finishes in roughly the time of one
search round-trip rather than four.

**Why a confidence threshold instead of a binary accept/reject?**
Fact-checking by an LLM is itself probabilistic. Surfacing a confidence score
(rather than a hard yes/no) lets the report be transparent about *how sure*
the system is — and the "excluded claims" section makes the fact-checker's
work visible rather than hiding rejected output.

**Why make Mem0 optional?**
The core pipeline should be runnable and demonstrable with just two API keys
(Claude + Tavily). Memory is a genuine enhancement — it lets the Orchestrator
build on past sessions — but requiring a third paid service for the system to
even start would raise the barrier to trying it. `ResearchMemory` degrades to
a no-op cleanly when `MEM0_API_KEY` is blank.
