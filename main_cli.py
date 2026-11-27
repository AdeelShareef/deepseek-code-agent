"""Command line entry point (GUI will call the same run_agent)."""
import argparse
import os
import sys

from dotenv import load_dotenv

from agent.client import DeepSeekClient, MockClient, DEFAULT_MODEL
from agent.cost import CostTracker
from agent.loop import run_agent


def main():
    p = argparse.ArgumentParser(description="DeepSeek code agent")
    p.add_argument("--doc", default="input/Architecture_Documentation.md")
    p.add_argument("--view", default="input/Architecture_View.md")
    p.add_argument("--out", default="output/space_fractions")
    p.add_argument("--model", default=DEFAULT_MODEL)
    p.add_argument("--limit", type=float, default=0.80, help="max USD to spend")
    p.add_argument("--max-turns", type=int, default=30)
    p.add_argument("--mock", action="store_true", help="free test run, no API call")
    a = p.parse_args()

    load_dotenv()
    client = MockClient() if a.mock else DeepSeekClient(os.getenv("DEEPSEEK_API_KEY", ""), a.model)
    result = run_agent(a.doc, a.view, a.out, client, CostTracker(a.limit), max_turns=a.max_turns)
    print(result)
    sys.exit(0 if result["status"] == "finished" else 1)


if __name__ == "__main__":
    main()
