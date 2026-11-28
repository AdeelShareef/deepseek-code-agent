# Design notes: how this agent relates to open-source Claude Code projects

The task asks for a simplified code agent informed by three open-source references. This note records
what was studied, what was adopted, and what was deliberately left out.

## What was studied

| Reference | What it is | What was taken from it |
|---|---|---|
| [anthropics/claude-code](https://github.com/anthropics/claude-code) | The official terminal agentic coding tool (plugins, commands, settings) | The overall product idea: a model that understands a task and acts on a workspace through tools, with natural-language instructions |
| [Windy3f3f3f3f/how-claude-code-works](https://github.com/Windy3f3f3f3f/how-claude-code-works) | An architecture analysis of Claude Code (chapters on the main loop, tool system, permissions, context, "minimal necessary components") | The **seven minimal components** of a coding agent (below) and the loop shape: *user input -> context assembly -> model decision -> tool execution -> result injection -> continue/stop*, repeated until the model stops calling tools |
| [ultraworkers/claw-code](https://github.com/ultraworkers/claw-code) | An open-source agent CLI (Rust workspace with `api`, `runtime`, `tools`, `plugins` crates) plus a deliberately narrow `claw-analog` variant that exposes only workspace file tools | The idea of a **small, predictable tool set confined to the workspace** and a separation between the API layer, the runtime loop and the tools |

Only the READMEs, the main-loop, minimal-components and permission chapters, and the top-level layout of these
repositories were read; the code was not copied. This agent is an independent, much smaller implementation.

## Mapping to the "seven minimal components"

| Component (from the analysis) | In this project |
|---|---|
| 1. Prompt orchestration | `agent/prompts.py`: system prompt with hard requirements, workflow, GUI kit docs; the parsed spec is injected as the first user message |
| 2. Tool registry | `tools/toolbox.py`: JSON-schema tool definitions (`write_file`, `read_file`, `list_dir`, `run_tests`, `finish`) and a dispatcher |
| 3. Agent loop | `agent/loop.py`: call model -> execute tool calls -> append results -> repeat until `finish`, budget stop, cancel or turn limit |
| 4. File operations | `write_file` / `read_file` / `list_dir`, all confined to the run's output folder |
| 5. Shell execution | Deliberately reduced to one tool, `run_tests` (pytest inside the generated project); no free-form shell |
| 6. Edit strategy | Whole-file writes (simple and robust for small generated projects); no diff/patch editing |
| 7. UX | A desktop GUI (PySide6) with live log, status and budget meter instead of a terminal REPL |

## Ideas adopted beyond the minimum

* **Budget tracking** (`agent/cost.py`): token usage from every API response is priced and the run is stopped
  automatically at a user-set limit, similar in spirit to the USD/turn checks the analysis describes for the query engine.
* **Defense in depth, reduced**: the analysis describes seven permission layers. This agent keeps the layers that
  matter for a file-generating agent: a path sandbox (`security/sandbox.py`: no `..`, no absolute paths, no escapes),
  a restricted tool set, read-only protection of the provided GUI kit, and warnings fed back to the model
  (for example when it uses a widget that is unreadable on macOS).
* **Self-repair**: the model runs the generated tests and fixes failures itself; results are fed back as tool output.
* **Structured preprocessing**: the two Markdown inputs are converted to compact JSON (requirements, components,
  assumptions and all eleven PlantUML diagram types) so the model receives a small, stable context
  (which also lets DeepSeek's prompt cache lower the cost).
* **Clean runs**: every run writes to an empty folder so a project is never mixed with an earlier run.

## Deliberately not implemented

Hooks, memory, skills, multi-agent teams, plan mode, MCP/plugins, streaming output, context compaction, and
interactive permission prompts. The task asks for a *simplified* agent, the generated projects are small, and a typical
run uses 10-25 turns, so none of these are needed to meet the requirements. They are the natural next steps.

## LLM

`deepseek-v4-pro` through the official DeepSeek API (`https://api.deepseek.com`, OpenAI-compatible function calling).
The user supplies their own API key in the GUI; it is kept in memory only.
