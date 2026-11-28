import os, subprocess, sys, textwrap
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from agent.client import MockClient
from agent.cost import CostTracker
from agent.kit import KIT_FILES
from agent.loop import run_agent
from tools.toolbox import ToolBox

DOC, VIEW = "input/Architecture_Documentation.md", "input/Architecture_View.md"


def test_kit_files_compile():
    assert set(KIT_FILES) == {"gui/theme.py", "gui/widgets.py"}
    for name, text in KIT_FILES.items():
        compile(text, name, "exec")


def test_run_seeds_kit_and_protects_it(tmp_path):
    r = run_agent(DOC, VIEW, tmp_path, MockClient(), CostTracker(), log=lambda *_: None)
    assert r["status"] == "finished"
    for rel in list(KIT_FILES) + ["gui/__init__.py"]:
        assert (tmp_path / rel).exists(), rel
    assert "FlatButton" in (tmp_path / "gui" / "widgets.py").read_text()


def test_model_cannot_overwrite_kit(tmp_path):
    box = ToolBox(tmp_path)
    box.protected = set(KIT_FILES)
    msg = box.dispatch("write_file", {"path": "gui/widgets.py", "content": "x = 1"})
    assert msg.startswith("ERROR") and "read-only" in msg
    assert box.dispatch("write_file", {"path": "gui/screens.py", "content": "x = 1"}).startswith("OK")


def test_kit_renders_in_tk(tmp_path):
    """Builds Starfield + Card + FlatButton in a real (hidden) Tk window; skipped without a display."""
    for rel, text in KIT_FILES.items():
        f = tmp_path / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(text, encoding="utf-8")
    (tmp_path / "gui" / "__init__.py").write_text("", encoding="utf-8")
    script = textwrap.dedent('''
        import tkinter as tk
        try:
            root = tk.Tk()
        except tk.TclError:
            print("SKIP"); raise SystemExit(0)
        root.withdraw(); root.geometry("900x650")
        from gui import theme
        from gui.widgets import Starfield, Router, Card, FlatButton, Label, ProgressBar, StarRating
        sky = Starfield(root); sky.pack(fill="both", expand=True); sky.start()
        router = Router(sky)
        card = Card(sky)
        clicked = []
        b = FlatButton(card.body, "Play", lambda: clicked.append(1)); b.pack()
        Label(card.body, "Hello", theme.H2).pack()
        ProgressBar(card.body).pack(fill="x")
        StarRating(card.body).pack()
        router.add("menu", card)
        router.show("menu")
        sky.add_text("TITLE", 0.5, 0.2)
        root.update(); root.update_idletasks()
        b._invoke()
        b.mark_correct(); b.set_enabled(False); b.reset()
        assert clicked == [1]
        root.destroy()
        print("OK")
    ''')
    r = subprocess.run([sys.executable, "-c", script], cwd=tmp_path, capture_output=True, text=True, timeout=90)
    out = r.stdout.strip().splitlines()[-1] if r.stdout.strip() else ""
    assert out in ("OK", "SKIP"), r.stdout + r.stderr
