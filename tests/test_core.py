import json, os, sys
import pytest
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from parser.md_parser import build_spec
from security.sandbox import safe_join, SecurityError
from agent.cost import CostTracker, BudgetExceeded
from tools.toolbox import ToolBox

DOC = "input/Architecture_Documentation.md"
VIEW = "input/Architecture_View.md"


def test_spec_has_requirements_and_components():
    s = build_spec(DOC, VIEW)
    reqs = s["documentation"]["requirements"]
    assert {"FR-1", "NFR-1", "ASR-1"} <= set(reqs)
    assert "GameComponent" in s["documentation"]["components"]


def test_spec_finds_all_11_diagram_types():
    s = build_spec(DOC, VIEW)
    types = {d["type"] for d in s["views"]["diagrams"]}
    assert {"UseCase", "Class", "State", "Sequence", "Deployment"} <= types
    assert s["views"]["diagram_count"] >= 11


def test_spec_extracts_state_machine_and_usecases():
    s = build_spec(DOC, VIEW)
    d = {x["name"]: x for x in s["views"]["diagrams"]}
    assert "GameOver" in d["StateDiagram"]["elements"]["states"]
    assert "Play Game" in d["UseCaseDiagram"]["elements"]["use_cases"]
    assert "Game" in d["ClassDiagram"]["elements"]["classes"]
    json.dumps(s)  # must be serialisable


@pytest.mark.parametrize("bad", ["../x.py", "/etc/passwd", "a/../../x", ""])
def test_sandbox_blocks_escape(tmp_path, bad):
    with pytest.raises(SecurityError):
        safe_join(tmp_path, bad)


def test_sandbox_allows_nested(tmp_path):
    assert safe_join(tmp_path, "a/b/c.py").parent.name == "b"


def test_cost_tracker_stops():
    c = CostTracker(limit_usd=0.01)
    c.add_usage({"prompt_tokens": 1000, "prompt_cache_hit_tokens": 0, "completion_tokens": 5000})
    with pytest.raises(BudgetExceeded):
        c.check()


def test_cost_cache_hits_are_cheaper():
    a, b = CostTracker(), CostTracker()
    a.add_usage({"prompt_tokens": 100000, "prompt_cache_hit_tokens": 0, "completion_tokens": 0})
    b.add_usage({"prompt_tokens": 100000, "prompt_cache_hit_tokens": 100000, "completion_tokens": 0})
    assert b.cost < a.cost


def test_toolbox_write_read_list(tmp_path):
    t = ToolBox(tmp_path)
    assert t.dispatch("write_file", {"path": "game/main.py", "content": "print(1)"}).startswith("OK")
    assert t.dispatch("read_file", {"path": "game/main.py"}) == "print(1)"
    assert "game/main.py" in t.dispatch("list_dir", {})


def test_toolbox_blocks_escape_and_unknown(tmp_path):
    t = ToolBox(tmp_path)
    assert "security" in t.dispatch("write_file", {"path": "../evil.py", "content": "x"})
    assert "unknown tool" in t.dispatch("rm_rf", {})


def test_toolbox_finish(tmp_path):
    t = ToolBox(tmp_path)
    t.dispatch("finish", {"summary": "done"})
    assert t.finished


def test_lint_flags_raw_tk_button(tmp_path):
    t = ToolBox(tmp_path)
    bad = "import tkinter as tk\nb = tk.Button(root, text='x', bg='#000', fg='#fff')\n"
    assert "WARNING" in t.dispatch("write_file", {"path": "gui/app.py", "content": bad})
    bad2 = "from tkinter import Tk, Button\nb = Button(root, text='x')\n"
    assert "WARNING" in t.dispatch("write_file", {"path": "gui/a2.py", "content": bad2})


def test_lint_allows_flatbutton_and_ttk(tmp_path):
    t = ToolBox(tmp_path)
    good = "import tkinter as tk\nfrom tkinter import ttk\nb = FlatButton(root, text='x')\nc = ttk.Button(root)\n"
    assert "WARNING" not in t.dispatch("write_file", {"path": "gui/ok.py", "content": good})
