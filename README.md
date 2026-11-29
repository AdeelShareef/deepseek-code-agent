# DeepSeek Code Agent: Space Fractions Generator

A desktop **code agent** that turns architecture documents into a working project. It reads two Markdown files (`Architecture_Documentation.md` and `Architecture_View.md`), converts them into a structured JSON spec, and lets **`deepseek-v4-pro`** (official DeepSeek API, function calling) build a complete desktop game, **Space Fractions**, by calling file and test tools in a loop.

- **Demo video:** https://youtu.be/XlZPEVSotak?si=bB4dBOJ5JIQo07c3
- **Windows download:** [`SpaceFractionsAgent.exe`](https://github.com/AdeelShareef/deepseek-code-agent/releases/latest/download/SpaceFractionsAgent.exe) (latest release, no Python needed)
- **Sample generated project:** [`examples/generated_game`](examples/generated_game)

---

## What it does

1. You choose the two input `.md` files, an output folder and a budget in the GUI, and paste your own DeepSeek API key.
2. The parser extracts requirements (FR / NFR / ASR), components, assumptions and all PlantUML diagrams (use case, class, object, state, activity, sequence, collaboration, package, component, deployment, container) into compact JSON.
3. The agent loop sends that JSON to `deepseek-v4-pro`. The model answers with **tool calls**; the agent executes them and returns the results, until the model calls `finish`.
4. The model writes the source code, `requirements.txt`, a README and pytest tests, runs the tests, and fixes failures on its own.
5. You get a ready-to-run desktop application in its own clean folder.

The generated game is a **desktop application** (Python + Tkinter), not a web app. The web/microservice stack mentioned in the architecture document is treated as non-binding background; the UML views drive the design.

## Architecture

```
GUI (PySide6)
   |
   v
parser/  (Markdown + PlantUML  ->  JSON spec)
   |
   v
agent/loop.py  <----------->  DeepSeek API (deepseek-v4-pro, function calling)
   |                              ^
   |   tool calls / results       |  token usage -> cost tracker (stops at budget)
   v
tools/toolbox.py   write_file | read_file | list_dir | run_tests | finish
   |
   v
security/sandbox.py   every path is confined to the run's output folder
```

| Folder / file | Purpose |
|---|---|
| `main.py` | Entry point of the GUI app (and of the `.exe`) |
| `main_cli.py` | Command-line runner (`--mock` for a free test run) |
| `gui/main_window.py` | PySide6 window: API key, input files, output folder, budget, Run / Cancel, live log and cost |
| `parser/md_parser.py` | Parses the two `.md` files into a JSON spec |
| `agent/loop.py` | The agent loop (tool calling, turn limit, cancel, budget stop) |
| `agent/client.py` | DeepSeek client (OpenAI-compatible API) and a scripted `MockClient` |
| `agent/prompts.py` | System prompt (desktop-only, readability rules, workflow) |
| `agent/cost.py` | Token and cost tracking, automatic stop at the budget limit |
| `agent/kit.py` | Tested GUI kit (theme, hover buttons, animated starfield, cards) written into every generated project |
| `tools/toolbox.py` | The tools the model can call, plus a GUI code check |
| `security/sandbox.py` | Path sandbox (blocks `..`, absolute paths and escapes) |
| `tests/` | Unit and end-to-end tests |
| `examples/generated_game/` | A complete project produced by one real agent run |
| `.github/workflows/build-exe.yml` | Builds, self-tests and releases the Windows `.exe` |
| `docs/` | The report (`REPORT.md`) and the design notes (`DESIGN_NOTES.md`) |

Full report: [`docs/REPORT.md`](docs/REPORT.md)  
Design notes (how this relates to the Claude Code reference projects): [`docs/DESIGN_NOTES.md`](docs/DESIGN_NOTES.md)

## Quick start

### Option A: Windows `.exe`

1. Download `SpaceFractionsAgent.exe` from the [Releases page](https://github.com/AdeelShareef/deepseek-code-agent/releases).
2. Double-click it. (Windows SmartScreen may warn about an unsigned app: choose *More info*, then *Run anyway*.)
3. Paste your DeepSeek API key, check the file paths, choose an output folder, keep **Test mode** unticked, and click **Run agent**.

### Option B: Run from source (macOS / Linux / Windows)

```bash
git clone https://github.com/AdeelShareef/deepseek-code-agent.git
cd deepseek-code-agent
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
python main.py                    # opens the GUI
```

Free test run with no API key and no cost:

```bash
python main_cli.py --mock --out output/demo
```

Real run from the command line (key in a `.env` file, never committed):

```bash
echo "DEEPSEEK_API_KEY=sk-your-key" > .env
python main_cli.py --limit 0.30 --out output/run1
```

## Using the GUI

| Field | Meaning |
|---|---|
| DeepSeek API key | Your own key. Kept in memory only, never saved or logged |
| Architecture_Documentation.md / Architecture_View.md | The two input files (the repo's `input/` folder is pre-filled) |
| Output directory | Where the generated project goes. If the folder is not empty, the agent creates a fresh `run_<date>_<time>` subfolder, so runs never mix |
| Budget limit (USD) | The agent stops automatically when the estimated cost reaches this value |
| Test mode | Free scripted run, no API call |

The log shows every turn, tool call and the running cost. **Cancel** stops after the current step; **Open output folder** opens the finished project.

## Cost control (target: under $1)

- Every API response's token usage (cache hit, cache miss, output) is priced and added up after each turn.
- The run **stops automatically** at the budget you set (default $0.80).
- The prompts are kept stable so DeepSeek's context cache lowers the input price, the spec is sent as compact JSON instead of raw documents, and there is a hard turn limit.
- Prices are constants in [`agent/cost.py`](agent/cost.py). Check them against the [DeepSeek pricing page](https://api-docs.deepseek.com/quick_start/pricing) and edit them if they change. DeepSeek's **Usage** page is the source of truth for what you were actually billed.

| Run | Turns | Tests passed | Estimated cost (from the app) |
|---|---|---|---|
| Sample run in `examples/generated_game` | 24 | 12 / 12 | about $0.18 |

Cost per run: a full generation run costs about $0.13 to $0.18 with `deepseek-v4-pro`; the app stops automatically at the budget limit you set.

Billed total from the DeepSeek Usage page for the whole task, including all tests and failed attempts during development: 0.83

## Safety and reliability features

- **Sandboxed file access.** The model can only write inside the run's output folder; `..`, absolute paths and symlink escapes are rejected.
- **Clean runs.** A non-empty output folder is never reused, so stale files from an earlier run cannot break a new project.
- **Readable GUI on every OS.** The prompt forbids coloured `tk.Button` (macOS ignores its background, which makes light text invisible) and requires a custom `FlatButton` with a fixed high-contrast palette. A check in `write_file` sends a warning back to the model if it uses `tk.Button` anyway.
- **Themed GUI kit.** Every generated project starts with a tested kit (`gui/theme.py`, `gui/widgets.py`): space-themed starfield background, cards, hover buttons and a progress bar. The kit files are read-only for the model, which builds the game screens on top of them.
- **Self-repair.** The model runs the generated tests and fixes failures itself (in the sample run it fixed one failing test, then all 12 passed).
- **Frozen-app support.** Inside the `.exe` the generated project's tests run in-process (there is no separate Python), with handling for the missing console of a windowed app.
- **No secrets in the repo.** `.env` is git-ignored and the GUI never writes the key to disk.

## Generated game (Space Fractions)

A desktop game for sixth-grade students practicing fractions: intro, main menu (Play, View Score, Help, Quit), multiple-choice fraction questions with feedback, score tracking, and pause, resume and game-over states. Questions are loaded from an editable `questions.json`, which is how an admin updates them. Game logic is separated from the GUI, so it is unit-tested without a window.

To play the sample (needs Python 3.11+ with Tkinter):

```bash
cd examples/generated_game
python main.py
python -m pytest -q       # 12 tests
```

## Tests and CI

```bash
python -m pytest -q       # the agent's own tests (parser, sandbox, cost, tools, loop, GUI)
```

GitHub Actions (`windows-latest`) runs the unit tests, builds `SpaceFractionsAgent.exe` with PyInstaller, then **self-tests the built `.exe`** (`SpaceFractionsAgent.exe --selftest`, a free mock run that exercises the parser, the agent loop, the tools, in-process pytest and the DeepSeek client object). It then runs a **GUI smoke test** that opens the real window inside the built `.exe` and checks that the bundled input files are found. The `.exe` is attached to a GitHub Release whenever a `v*` tag is pushed.

**Manual testing:** besides the automated Windows build, the released `.exe` and the generated game were run by hand on Windows laptops.

## Limitations

- The agent produces what the model produces; quality varies between runs, which is why the loop runs and fixes tests itself.
- The cost shown is an estimate from the prices in `agent/cost.py`; the DeepSeek Usage page is authoritative.
- The `.exe` is unsigned, so Windows may show a SmartScreen warning.
- The generated game needs Python 3.11+ with Tkinter to run; the agent app itself does not need Python.

## License

For evaluation and educational use.
