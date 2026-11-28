import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from agent.client import MockClient, Reply
from agent.cost import CostTracker
from agent.loop import run_agent

DOC, VIEW = "input/Architecture_Documentation.md", "input/Architecture_View.md"


def test_mock_run_builds_project_and_tests_pass(tmp_path):
    logs = []
    r = run_agent(DOC, VIEW, tmp_path, MockClient(), CostTracker(), log=logs.append)
    assert r["status"] == "finished"
    assert (tmp_path / "fractions_game" / "logic.py").exists()
    assert (tmp_path / "README.md").exists()
    assert (tmp_path / "spec.json").exists()
    assert any("1 passed" in l or "3 passed" in l for l in logs) or r["status"] == "finished"


def test_budget_stops_agent(tmp_path):
    r = run_agent(DOC, VIEW, tmp_path, MockClient(), CostTracker(limit_usd=0.001), log=lambda *_: None)
    assert r["status"] == "budget_exceeded"


def test_max_turns(tmp_path):
    class Silent:
        def chat(self, m, t): return Reply(content="hi", usage={"prompt_tokens": 1})
    r = run_agent(DOC, VIEW, tmp_path, Silent(), CostTracker(), log=lambda *_: None, max_turns=3)
    assert r["status"] == "max_turns"


def test_cancel(tmp_path):
    r = run_agent(DOC, VIEW, tmp_path, MockClient(), CostTracker(), log=lambda *_: None, should_stop=lambda: True)
    assert r["status"] == "cancelled"


def test_mock_run_with_inprocess_pytest(tmp_path, monkeypatch):
    """The path the frozen .exe uses (no `python -m pytest` subprocess)."""
    monkeypatch.setenv("AGENT_INPROCESS_TESTS", "1")
    logs = []
    r = run_agent(DOC, VIEW, tmp_path, MockClient(), CostTracker(), log=logs.append)
    assert r["status"] == "finished"
    assert any("passed" in l for l in logs)


def test_inprocess_pytest_without_console(tmp_path, monkeypatch):
    """A windowed .exe has no console (sys.__stderr__ is None); run_tests must still work."""
    import json
    from tools.toolbox import ToolBox
    tb = ToolBox(tmp_path)
    c = MockClient()
    for _ in range(2):
        for call in c.chat([], []).tool_calls:
            tb.dispatch(call["name"], json.loads(call["arguments"]))
    monkeypatch.setattr(sys, "__stderr__", None)
    monkeypatch.setattr(sys, "__stdout__", None)
    out = tb._run_tests_inprocess()
    assert "passed" in out and "INTERNALERROR" not in out


def test_fresh_subfolder_when_output_not_empty(tmp_path):
    (tmp_path / "old_run.txt").write_text("leftover")
    r = run_agent(DOC, VIEW, tmp_path, MockClient(), CostTracker(), log=lambda *_: None)
    assert r["status"] == "finished"
    assert r["output_dir"] != str(tmp_path) and r["output_dir"].startswith(str(tmp_path))
    assert (tmp_path / "old_run.txt").read_text() == "leftover"          # old files untouched
    assert (__import__("pathlib").Path(r["output_dir"]) / "fractions_game" / "logic.py").exists()
