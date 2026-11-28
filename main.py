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


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    from gui.main_window import main
    main()
