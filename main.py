"""Double-click entry point (this file becomes the .exe).

`main.py --selftest` runs a free mock job without opening a window; CI uses it to
check that the built .exe really works.
"""
import sys


def selftest() -> int:
    import tempfile
    from pathlib import Path
    from agent.client import MockClient
    from agent.cost import CostTracker
    from agent.loop import run_agent
    from app_paths import resource_dir

    lines = []
    log_path = Path("selftest.log")
    log_path.write_text("", encoding="utf-8")

    def log(line):
        # written line by line (a windowed .exe has no console), so if the run ever hangs
        # the log still shows how far it got
        lines.append(line)
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(line + "\n")

    try:
        log("selftest started")
        out = Path(tempfile.mkdtemp(prefix="agent_selftest_"))
        inp = resource_dir() / "input"
        r = run_agent(inp / "Architecture_Documentation.md", inp / "Architecture_View.md",
                      out, MockClient(), CostTracker(), log=log)
        ok = r["status"] == "finished" and (out / "fractions_game" / "logic.py").exists() \
            and any("passed" in l for l in lines)
        from agent.client import DeepSeekClient     # builds the real client object (no network call)
        DeepSeekClient("sk-selftest-dummy")
        log("real DeepSeek client object created OK")
        log(f"SELFTEST {'PASS' if ok else 'FAIL'}: {r}")
        return 0 if ok else 1
    except Exception as e:
        log(f"SELFTEST ERROR: {e!r}")
        return 2


def gui_smoketest() -> int:
    """Opens the real window for two seconds. CI runs this on the built .exe to prove that the
    PySide6 GUI starts and that the bundled input files are found. Result goes to gui_smoketest.log."""
    from pathlib import Path
    log = Path("gui_smoketest.log")
    try:
        from PySide6.QtCore import QTimer
        from PySide6.QtWidgets import QApplication
        app = QApplication(sys.argv)
        app.setStyle("Fusion")
        from gui.main_window import MainWindow
        w = MainWindow()
        w.show()
        QTimer.singleShot(2000, app.quit)
        app.exec()
        checks = {
            "window created": w.width() > 100 and w.height() > 100,
            "bundled documentation file found": Path(w.doc.text()).is_file(),
            "bundled views file found": Path(w.view.text()).is_file(),
            "run button present": w.run_btn.isEnabled(),
        }
        failed = [name for name, ok in checks.items() if not ok]
        log.write_text("\n".join(f"{'ok  ' if ok else 'FAIL'} {name}" for name, ok in checks.items())
                       + ("\nGUI SMOKETEST FAIL" if failed else "\nGUI SMOKETEST PASS") + "\n", encoding="utf-8")
        return 1 if failed else 0
    except Exception as e:
        log.write_text(f"GUI SMOKETEST ERROR: {e!r}\n", encoding="utf-8")
        return 2


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    if "--gui-smoketest" in sys.argv:
        sys.exit(gui_smoketest())
    from gui.main_window import main
    main()
