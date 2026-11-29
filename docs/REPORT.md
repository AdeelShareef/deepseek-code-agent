# Task 1 Report: A Code Agent that Generates the Space Fractions Desktop Game with DeepSeek v4 Pro

Adeel Shareef | adeelsharif561@gmail.com | 29 November 2026

Repository: https://github.com/AdeelShareef/deepseek-code-agent  
Windows .exe: https://github.com/AdeelShareef/deepseek-code-agent/releases/latest  
Demo video: linked in the submission email and the README

## 1. Summary

I built a simplified code agent with a desktop GUI. The user supplies a DeepSeek API key, the two architecture files (**Architecture_Documentation.md** and **Architecture_View.md**) and an output folder. The agent converts the files into structured JSON and then lets **deepseek-v4-pro** (official DeepSeek API, function calling) build a complete project by calling file and test tools in a loop: source code, requirements.txt, README and pytest tests. The generated product is a **desktop game** (Python and Tkinter), as the email requires, not a web application. A Windows .exe is built, self-tested and released automatically by GitHub Actions.

| | |
|---|---|
| **Model** | deepseek-v4-pro through https://api.deepseek.com (OpenAI-compatible function calling) |
| **Agent application** | Python 3.12, PySide6 GUI, packaged with PyInstaller into one Windows .exe |
| **Automated tests** | 28 tests for the agent; 12 tests inside the generated sample project |
| **Sample run** | 24 turns, 12 of 12 tests passing, about $0.18 (app estimate, limit set to $0.20) |
| **Total spend for the whole task** | 5.56 CNY (about $0.83 at roughly 6.7 CNY per USD): 157 API requests, 4.94 million tokens, including every test and failed attempt (DeepSeek Usage page, 29 Nov 2026) |

## 2. Requirements and what was delivered

| Requirement | Delivered | Evidence |
|---|---|---|
| Simplified code agent, informed by open-source Claude Code projects | Tool-calling agent loop, tool registry, path sandbox, budget guard | docs/DESIGN_NOTES.md |
| LLM must be deepseek-v4-pro via the official API | DeepSeek client with function calling; several real end-to-end runs | agent/client.py |
| Windows .exe, double click, no Python needed | PyInstaller one-file build, released by CI | Release v1.2; CI self-test and GUI smoke test on windows-latest |
| Minimal GUI: API key, input files, run, output folder | PySide6 window; also budget limit, Cancel, live log, cost meter | gui/main_window.py |
| Inputs: the two .md files, preprocessed to JSON | Parser extracts FR/NFR/ASR requirements, components, assumptions and all 14 PlantUML diagrams | parser/md_parser.py |
| Output: project layout, source, dependency file, README, tests | All delivered by the agent (a Dockerfile is optional and skipped for a desktop app) | examples/generated_game |
| Email: desktop game; token cost within one dollar | Tkinter game; sample run about $0.18; total task spend about $0.83 | DeepSeek Usage page; demo video |

## 3. Architecture and how a run works

```
Desktop GUI (PySide6) -> Parser (Markdown + PlantUML -> JSON) -> Agent loop <-> DeepSeek API (deepseek-v4-pro)
                                                                   |  ^
                          Cost guard (budget / turns) <------------+  |
                                                                   v  |
                                       Tools + sandbox (write/read/list files, run_tests, finish)
                                                                   |
                                       Generated project (source, tests, README + GUI kit)
```

1. **Parse.** The two Markdown files become one compact JSON spec: requirements, components, assumptions, and every diagram with its actors, use cases, classes, states and messages.
2. **Seed.** A tested GUI kit (theme, hover buttons, animated starfield, cards, progress bar) is written into a new, empty project folder and made read-only for the model.
3. **Loop.** The spec and a system prompt go to deepseek-v4-pro. The model answers with tool calls (write_file, read_file, list_dir, run_tests, finish); the agent runs them inside the sandbox and returns the results.
4. **Self-repair.** The model runs the generated pytest suite and fixes failures itself.
5. **Guard rails.** Token usage of every response is priced. The run stops at the user's budget limit, at 30 turns, or when the user cancels.
6. **Result.** A project folder with source code, tests, README and requirements.txt.

## 4. Engineering problems found and fixed

| Problem | Cause | Fix |
|---|---|---|
| Button text invisible in the generated game on macOS | tk.Button ignores its background colour on macOS, so light text appeared on white | FlatButton widget built from a Label; prompt rule; a check in write_file that warns the model if it uses tk.Button |
| run_tests crashed inside the Windows .exe (INTERNALERROR) | A windowed .exe has no console, and pytest's faulthandler plugin requires sys.__stderr__. The app's own executable cannot be used to launch a pytest subprocess either | pytest runs in-process with faulthandler disabled; generated modules are isolated and restored. Reproduced and verified with a frozen build |
| New projects polluted by files of earlier runs | The output folder was reused between runs | A non-empty folder gets a fresh run_YYYYMMDD_HHMMSS subfolder |
| CI run hung without an error | No time limits; the self-test wrote its log only at the end | Per-step timeouts, step-by-step self-test log, plus a GUI smoke test that opens the real window inside the .exe |
| Budget field showed no value in the redesigned window | The spin box's inner field collapsed under custom styling | Replaced by a validated numeric field |
| Plain, hard-to-read generated game window | The model invented its own styling on every run | Tested GUI kit seeded into every project; its files are protected from being overwritten |

## 5. Results and cost

| | |
|---|---|
| **Turns** | 24 |
| **Tests in the generated project** | 12 of 12 pass (the model fixed one failing test by itself) |
| **Estimated cost of the run** | about $0.18, with the budget limit set to $0.20 |
| **Cache hits** | over 98% of input tokens were served from DeepSeek's cache, because the prompt prefix stays identical |
| **Generated files** | game logic, GUI screens, questions.json (admin-editable), tests, README, requirements.txt |

The cost shown inside the app is an estimate from price constants in agent/cost.py; DeepSeek's Usage page is the authoritative figure. For the whole task, including every test and failed attempt, DeepSeek billed 5.56 CNY (about $0.83).

## 6. Relation to the reference projects

The three references were studied for their agent architecture: anthropics/claude-code, Windy3f3f3f3f/how-claude-code-works and ultraworkers/claw-code. From the architecture analysis I adopted the seven minimal components of a coding agent: prompt orchestration (agent/prompts.py), tool registry (tools/toolbox.py), agent loop (agent/loop.py), file operations, shell execution (reduced to a single run_tests tool), edit strategy (whole-file writes) and user interface (the PySide6 window). Budget tracking and a reduced form of defense-in-depth (path sandbox, restricted tools, read-only GUI kit) come from the same analysis. Only READMEs, selected chapters and repository layouts were read; no code was copied. Details: docs/DESIGN_NOTES.md.

## 7. Limitations and next steps

- The .exe is built and tested by GitHub's Windows runner (self-test and GUI smoke test). I developed on macOS and did not click through it on a physical Windows PC. It is unsigned, so Windows SmartScreen may show a warning.
- Output quality varies between runs. Self-repair fixes failing tests but cannot guarantee design quality, and it could in principle weaken a test. The generated game needs Python 3.11+ with Tkinter.
- Not implemented: context compaction, memory, hooks, plan mode, multi-agent work and diff-based editing. They are not needed for runs of 10 to 25 turns. One early run used its whole 16,000-token output cap on the first turn before calling any tool.
- Next steps: an automatic visual check of generated screens, partial file edits, code signing for the .exe, an optional Dockerfile.
