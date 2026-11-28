# Space Fractions

A desktop learning game for 6th-grade students. The player answers fraction
questions to fuel a rocket, earns a star rating at the end, and can review
their best scores. The game is built with Python 3.11+ and the Tkinter standard
library only; the architecture documentation's web/microservice stack is treated
as non-binding background for this desktop implementation.

## Run the game

```bash
python -m pip install -r requirements.txt   # only needed for pytest
python main.py
```

The game expects `questions.json` in the project root. Scores are written to
`scores.json` automatically.

## Run the tests

```bash
python -m pytest
```

## Project structure

```
main.py                  desktop entry point
gui/
  app.py                 Tk root, Starfield, Router, screen wiring
  screens.py             all seven screens as Cards
  theme.py               read-only GUI kit: colours, sizes, fonts
  widgets.py             read-only GUI kit: Starfield, Router, Card, buttons
game_logic/
  __init__.py            public logic API
  question.py            Question model and questions.json loader
  game.py                Game state machine (Playing, Paused, GameOver)
  scores.py              JSON-backed best-five score store
questions.json           admin-editable fraction question bank
tests/
  test_game_logic.py     pytest tests for the logic layer
```

## Admin: update questions

Edit `questions.json` in the project root. It must be a JSON array where every
question has:

```json
{
  "id": "q11",
  "prompt": "2/5 + 1/5 =",
  "options": ["3/5", "3/10", "1/5", "2/10"],
  "answer": "3/5",
  "explanation": "The denominators match, so add the numerators."
}
```

Rules enforced by `game_logic.load_questions`:

- `prompt`, `answer`, and `explanation` must be non-empty.
- `options` must contain at least two unique values.
- `answer` must be one of the `options`.
- The file must contain at least one question.

Options are shuffled when a game starts, so the admin does not need to reorder
answers manually.

## Game rules and states

- The game loads every question from `questions.json` (the shipped file contains
  10 questions).
- State machine: `Playing` -> `Paused` -> `Playing` -> `GameOver`.
- Click an answer or press keys `1`-`4`. Press `Esc` to pause.
- After each answer the game shows feedback and an explanation.
- At the end the player receives:
  - 3 stars for 90% or more correct
  - 2 stars for 60% or more
  - 1 star for 30% or more
  - 0 stars below 30%
- The best five scores are persisted locally in `scores.json`.

## Mapping to the source specification

### Functional requirement

| Requirement | Implementation |
| --- | --- |
| FR-1 Play game | Intro story, main menu, 10-question game, pause, feedback, GameOver/end screen, star rating, and score saving. |

### Non-functional requirement

| Requirement | Implementation |
| --- | --- |
| NFR-1 Performance | Desktop app with no network, database, or external services; logic is pure Python and all questions are local JSON, so game flow is immediate. |

### Architectural significance requirements

| Requirement | Implementation |
| --- | --- |
| ASR-1 Data durability | Scores are persisted to `scores.json` after every completed game. |
| ASR-2 (blank in source) | Not applicable. |

### UML view traceability

| UML view | Source element | Code location |
| --- | --- | --- |
| Use Case: Play Game | `GameScreen`, `Game` | `gui/screens.py`, `game_logic/game.py` |
| Use Case: View Score | `ScoresScreen`, `ScoreStore` | `gui/screens.py`, `game_logic/scores.py` |
| Use Case: View Help | `HelpScreen` | `gui/screens.py` |
| Use Case: Update Questions | `questions.json` + `load_questions` | `questions.json`, `game_logic/question.py` |
| Class: Game | `Game` | `game_logic/game.py` |
| Class: Question | `Question` | `game_logic/question.py` |
| Class: User/Admin | No login needed; the end user and question-file editor are represented by the GUI and JSON loader respectively | `gui/app.py`, `questions.json` |
| State: Playing/Paused/GameOver | `GameState` and `Game` transitions | `game_logic/game.py` |
| Sequence: Play Game | `GameScreen.choose -> Game.submit_answer -> render feedback` | `gui/screens.py`, `game_logic/game.py` |
| Sequence: Update Questions | Admin edits JSON; `load_questions` validates on startup | `game_logic/question.py` |
