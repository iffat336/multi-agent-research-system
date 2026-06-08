"""CLI entry point.

Usage:
    python main.py "The economic impact of remote work on city housing markets"
"""

import argparse
import sys

from dotenv import load_dotenv
from rich.console import Console
from rich.markdown import Markdown

load_dotenv()

from src.pipeline import build_pipeline  # noqa: E402  (must load .env first)


def main() -> int:
    parser = argparse.ArgumentParser(description="Multi-agent research & report system")
    parser.add_argument("topic", help="The topic to research, in quotes")
    args = parser.parse_args()

    console = Console()
    console.print(f"[bold cyan]Researching:[/bold cyan] {args.topic}\n")

    pipeline = build_pipeline()
    report = pipeline.run(args.topic)

    console.print(Markdown(report.report))
    return 0


if __name__ == "__main__":
    sys.exit(main())
