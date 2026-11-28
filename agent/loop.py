"""The agent loop: LLM asks for tools -> we run them -> we send results back."""
import json
import time
from pathlib import Path

from agent.cost import CostTracker, BudgetExceeded
from agent.kit import KIT_FILES
from agent.prompts import SYSTEM_PROMPT, build_user_prompt
from parser.md_parser import build_spec_json
from tools.toolbox import ToolBox, TOOL_SCHEMAS

MAX_TOOL_RESULT = 3000


def run_agent(doc_path, view_path, out_dir, client, cost: CostTracker | None = None,
              log=print, max_turns: int = 30, should_stop=lambda: False) -> dict:
    cost = cost or CostTracker()
    out_dir = Path(out_dir)
    if out_dir.exists() and any(out_dir.iterdir()):
        # never mix a new run with files of an earlier run (stale tests / modules break the project)
        stamp, n = time.strftime("run_%Y%m%d_%H%M%S"), 1
        fresh = out_dir / stamp
        while fresh.exists():
            n += 1
            fresh = out_dir / f"{stamp}_{n}"
        out_dir = fresh
        log(f"Output folder is not empty - using a fresh subfolder: {out_dir.name}")
    box = ToolBox(out_dir)
    for rel, text in KIT_FILES.items():         # tested GUI kit: theme + widgets (read-only for the model)
        target = box.root / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
    (box.root / "gui" / "__init__.py").write_text("", encoding="utf-8")
    box.protected = set(KIT_FILES)
    log("GUI kit added: " + ", ".join(KIT_FILES))

    log("Step 1/3: parsing input files to JSON ...")
    spec_json = build_spec_json(doc_path, view_path)
    (out_dir / "spec.json").write_text(spec_json, encoding="utf-8")

    messages = [{"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": build_user_prompt(spec_json)}]
    log("Step 2/3: agent working ...")
    status = "max_turns"
    try:
        for turn in range(1, max_turns + 1):
            if should_stop():
                status = "cancelled"; break
            reply = client.chat(messages, TOOL_SCHEMAS)
            cost.add_usage(reply.usage)
            log(f"[turn {turn}] {cost.summary()}")
            cost.check()

            msg = {"role": "assistant", "content": reply.content or None}
            if reply.reasoning:
                msg["reasoning_content"] = reply.reasoning
            if reply.tool_calls:
                msg["tool_calls"] = [{"id": c["id"], "type": "function",
                                      "function": {"name": c["name"], "arguments": c["arguments"]}}
                                     for c in reply.tool_calls]
            messages.append(msg)

            if not reply.tool_calls:
                messages.append({"role": "user", "content":
                                 "Continue using tools. Call finish when the project is complete."})
                continue

            for c in reply.tool_calls:
                try:
                    args = json.loads(c["arguments"] or "{}")
                except json.JSONDecodeError:
                    args = None
                result = box.dispatch(c["name"], args) if args is not None else "ERROR: invalid JSON arguments"
                shown = c["name"] + (f" {args.get('path','')}" if isinstance(args, dict) else "")
                lines = [l for l in (result or "").splitlines() if l.strip()]
                if c["name"] == "run_tests":   # pytest prints its summary ("3 passed") last
                    lines = [l for l in lines if "pytest exit code" not in l] or lines
                    brief = lines[-1] if lines else ""
                else:
                    brief = lines[0] if lines else ""
                warn = "  [warning sent to model]" if "WARNING" in (result or "") else ""
                log(f"  tool: {shown.strip()} -> {brief[:90]}{warn}")
                messages.append({"role": "tool", "tool_call_id": c["id"], "content": result[:MAX_TOOL_RESULT]})
            if box.finished:
                status = "finished"; break
    except BudgetExceeded as e:
        status = "budget_exceeded"; log(f"STOPPED: {e}")

    log("Step 3/3: done. Status = " + status)
    return {"status": status, "summary": box.summary, "cost_usd": round(cost.cost, 4),
            "output_dir": str(out_dir)}
