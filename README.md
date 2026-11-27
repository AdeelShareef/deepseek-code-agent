# DeepSeek Code Agent - Space Fractions generator

A simplified Claude-Code-style **code agent** with a desktop GUI. It reads two architecture files
(`Architecture_Documentation.md`, `Architecture_View.md`), converts them to structured JSON, and lets
**deepseek-v4-pro** (official DeepSeek API) build a complete project through tool calls.

## How it works

```
GUI (PySide6) -> parser (md -> JSON spec) -> agent loop <-> DeepSeek API (function calling)
                                               |
                                               +-> tools: write_file / read_file / list_dir / run_tests / finish
                                                   (sandboxed to the chosen output directory)
```

| Folder | Purpose |
|---|---|
| `parser/` | Parses the Markdown requirements and the 11 PlantUML diagram types into JSON |
| `agent/` | LLM client (DeepSeek + free mock), agent loop, system prompt, cost tracker |
| `tools/` | The tools the model can call |
| `security/` | Path sandbox: the agent cannot write outside the output directory |
| `gui/` | Desktop window: API key, input files, output folder, Run/Cancel, live log + cost |
| `tests/` | Unit and end-to-end tests (run with `python -m pytest -q`) |

**Cost control:** every API response's token usage is priced; the run stops automatically when the
budget limit (default $0.80) is reached. Check current prices on the DeepSeek pricing page and adjust
`agent/cost.py` if needed.

**Output:** project layout and source code, `requirements.txt`, `README.md`, and pytest tests
for the generated Space Fractions desktop game.

## Run from source

```bash
python3 -m venv venv && source venv/bin/activate     # Windows: venv\Scripts\activate
pip install -r requirements.txt
python main.py                                       # GUI
python main_cli.py --mock --out output/demo          # free test run, no API key needed
```

Put your key in the GUI box, or in a `.env` file (`DEEPSEEK_API_KEY=sk-...`, never commit it) for the CLI.

## Windows .exe

GitHub Actions (`.github/workflows/build-exe.yml`) builds `SpaceFractionsAgent.exe` on every push,
runs the tests, and self-tests the built `.exe`. Download it from the **Actions** run (artifact) or,
for tagged versions (`git tag v1.0 && git push --tags`), from **Releases**. No Python is needed to run it.

The agent generates the game's source code; to *play* the generated game, Python 3.11+ is needed
(`python -m fractions_game` or as described in the generated README).
