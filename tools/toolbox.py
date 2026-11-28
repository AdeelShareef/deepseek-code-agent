"""Tools the LLM may call. Every path is sandboxed to the output directory."""
import contextlib
import io
import json
import os
import re
import subprocess
import sys
from pathlib import Path

from security.sandbox import safe_join, SecurityError

MAX_READ = 20000

TOOL_SCHEMAS = [
    {"type": "function", "function": {
        "name": "write_file", "description": "Create or overwrite a file inside the project.",
        "parameters": {"type": "object", "properties": {
            "path": {"type": "string", "description": "Relative path, e.g. game/main.py"},
            "content": {"type": "string"}}, "required": ["path", "content"]}}},
    {"type": "function", "function": {
        "name": "read_file", "description": "Read a file from the project.",
        "parameters": {"type": "object", "properties": {"path": {"type": "string"}}, "required": ["path"]}}},
    {"type": "function", "function": {
        "name": "list_dir", "description": "List files in the project (or a sub folder).",
        "parameters": {"type": "object", "properties": {"path": {"type": "string"}}}}},
    {"type": "function", "function": {
        "name": "run_tests", "description": "Run pytest inside the generated project and return the output.",
        "parameters": {"type": "object", "properties": {}}}},
    {"type": "function", "function": {
        "name": "finish", "description": "Call when the project is complete.",
        "parameters": {"type": "object", "properties": {"summary": {"type": "string"}}, "required": ["summary"]}}},
]


_RAW_BUTTON = re.compile(r"(?<![\w.])(?:tk|tkinter)\.Button\s*\(")
_IMPORTED_BUTTON = re.compile(r"from\s+tkinter\s+import[^\n]*\bButton\b")


def lint_gui_code(path: str, content: str) -> list:
    """Cheap checks for known GUI problems; the result is sent back to the model."""
    warnings = []
    if path.endswith(".py") and "tkinter" in content:
        raw = _RAW_BUTTON.search(content) or (_IMPORTED_BUTTON.search(content)
                                              and re.search(r"(?<![\w.])Button\s*\(", content))
        if raw:
            warnings.append(
                "WARNING: tkinter.Button is used. On macOS its bg is ignored, so light text becomes "
                "invisible. Replace it with the custom FlatButton(tk.Label) widget (explicit bg/fg, "
                "hover colours, <Button-1> command) in gui/widgets.py and rewrite this file.")
    return warnings


class ToolBox:
    def __init__(self, root):
        self.root = Path(root).resolve()
        self.root.mkdir(parents=True, exist_ok=True)
        self.finished = False
        self.protected = set()      # relative paths the model may not overwrite (the GUI kit)
        self.summary = ""

    def dispatch(self, name: str, args: dict) -> str:
        try:
            fn = getattr(self, f"_t_{name}", None)
            if fn is None:
                return f"ERROR: unknown tool {name}"
            return fn(**(args or {}))
        except SecurityError as e:
            return f"ERROR (security): {e}"
        except TypeError as e:
            return f"ERROR: bad arguments: {e}"
        except Exception as e:  # report back to the model instead of crashing
            return f"ERROR: {type(e).__name__}: {e}"

    def _t_write_file(self, path, content):
        p = safe_join(self.root, path)
        rel = p.relative_to(self.root).as_posix()
        if rel in self.protected:
            return (f"ERROR: {rel} is part of the provided GUI kit and is read-only. Import it instead "
                    "(from gui import theme / from gui.widgets import ...). Put extra widgets or screens in a new file.")
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
        msg = f"OK: wrote {path} ({len(content)} chars)"
        for w in lint_gui_code(path, content):
            msg += "\n" + w
        return msg

    def _t_read_file(self, path):
        p = safe_join(self.root, path)
        if not p.is_file():
            return f"ERROR: not a file: {path}"
        return p.read_text(encoding="utf-8", errors="replace")[:MAX_READ]

    def _t_list_dir(self, path="."):
        p = self.root if path in (".", "") else safe_join(self.root, path)
        if not p.is_dir():
            return f"ERROR: not a directory: {path}"
        items = sorted(str(f.relative_to(self.root)).replace("\\", "/") for f in p.rglob("*")
                       if f.is_file() and "__pycache__" not in f.parts and ".pytest_cache" not in f.parts)
        return "\n".join(items) or "(empty)"

    def _t_run_tests(self):
        # Inside a PyInstaller .exe, sys.executable is the app itself, so `python -m pytest`
        # would relaunch the GUI. Run pytest in-process there instead.
        if getattr(sys, "frozen", False) or os.environ.get("AGENT_INPROCESS_TESTS") == "1":
            return self._run_tests_inprocess()
        r = subprocess.run([sys.executable, "-m", "pytest", "-q", "--tb=short", "-x"],
                           cwd=self.root, capture_output=True, text=True, timeout=120)
        return (r.stdout + r.stderr)[-4000:] or "(no output)"

    def _run_tests_inprocess(self):
        import pytest
        buf, old_cwd, root = io.StringIO(), os.getcwd(), str(self.root)
        # Top-level names of the generated project (game, gui, tests, ...). Modules with those
        # names may already exist in this process (stale copies from an earlier run, or this
        # app's own `gui` package), so hide them during the run and restore them afterwards.
        names = {p.name for p in self.root.iterdir() if p.is_dir() and not p.name.startswith(".")}
        # pytest imports test files by bare name (test_logic, conftest ...), so include those too
        names |= {p.stem for p in self.root.rglob("*.py") if p.stem != "__init__"}
        top = lambda mod_name: mod_name.split(".")[0]
        saved = {n: m for n, m in sys.modules.items() if top(n) in names}
        for n in saved:
            del sys.modules[n]
        sys.path.insert(0, root)
        os.chdir(root)
        try:
            with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
                # A windowed .exe has no console: sys.__stderr__ is None, and pytest's faulthandler
                # plugin asserts it exists (INTERNALERROR AssertionError), so switch that plugin off.
                code = pytest.main(["-q", "--tb=short", "-x", "-p", "no:cacheprovider",
                                    "-p", "no:faulthandler", "--capture=sys", root])
        finally:
            os.chdir(old_cwd)
            if root in sys.path:
                sys.path.remove(root)
            for n in [n for n in sys.modules if top(n) in names]:   # drop the generated copies
                del sys.modules[n]
            sys.modules.update(saved)                                # put the originals back
        return (buf.getvalue() + f"\n(pytest exit code {int(code)})")[-4000:]

    def _t_finish(self, summary):
        self.finished, self.summary = True, summary
        return "Finished."
