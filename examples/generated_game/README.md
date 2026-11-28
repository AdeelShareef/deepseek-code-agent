# Space Fractions

Space Fractions is a desktop learning game for 6th-grade students. It is built
with Python 3.11+ and the standard-library Tkinter GUI toolkit. The web,
microservice, and Kubernetes material in the architecture document is treated
as background context only; this implementation is intentionally a desktop app.

## How to Run

```bash
python3 --version          # must be 3.11+
python3 -m pip install -r requirements.txt
python3 main.py
```

The app opens a 1000x720 window (minimum 900x650). Use the on-screen buttons:

- **Play Game** - start a shuffled fraction quiz.
- **View Score** - see the latest and best saved scores.
- **Help** - read instructions and the admin question-update note.
- **Admin: Reload questions.json** - reload externally edited questions.
- **Quit** - exit the app.

## Admin Question Updates

Edit `questions.json` in the project root, then click
**Admin: Reload questions.json** from the main menu. No login is required.

Each question entry looks like:

```json
{
  "id": "sf1",
  "prompt": "What is 1/2 + 1/4?",
  "options": ["3/4", "2/6", "1/8", "2/4"],
  "correct_index": 0
}
```

`correct_index` is a zero-based index into `options`. The file must contain a
`"questions"` list with at least one valid question.

## Project Structure

```
main.py                 # desktop entry point
questions.json          # admin-editable question bank
requirements.txt        # test dependency only; app uses Tkinter stdlib
game/
  __init__.py
  logic.py              # pure game logic: Question, Game, QuestionBank, ScoreStore
gui/
  __init__.py
  app.py                # Tkinter screens and event handlers
  theme.py              # single fixed colour/font palette
  widgets.py            # FlatButton(tk.Label) used for every clickable button
tests/
  test_logic.py         # pytest tests for the logic layer only
```

## Mapping to Requirements

| Requirement | Implementation |
| --- | --- |
| FR-1 Play game | `Game` state machine and `show_playing()`/`show_game_over()` screens. |
| NFR-1 Performance | Desktop app has no network calls; question bank loads once and game logic is O(1) per answer. |
| ASR-1 Data durability | `ScoreStore` persists scores to `scores.json`; questions are persisted in `questions.json`. |
| ASR-2 (empty) | Treated as no additional requirement. |

## Mapping to UML Views

| UML View | Where reflected |
| --- | --- |
| UseCaseDiagram | Main menu buttons implement Play Game, View Score, View Help, and Admin Reload questions. |
| ClassDiagram | `Game`, `Question`, `QuestionBank`, and `ScoreStore` live in `game/logic.py`; GUI classes are in `gui/`. |
| StateDiagram | `Game.PLAYING`, `Game.PAUSED`, and `Game.GAME_OVER` implement `Playing`, `Paused`, `GameOver`, with `pause()`, `resume()`, and `gameOver()` transitions. |
| Sequence/Collaboration diagrams | `Game.current_question()` returns a prompt/options; `submit_answer()` checks an answer; the GUI displays the result and advances. |
| ActivityDiagram | Play flow is answer -> immediate feedback -> next -> final score -> Game Over. |
| Package/Component/Deployment/Container diagrams | In this desktop delivery the distributed components are collapsed into `game/` and `gui/`, while still preserving the same responsibilities. |

## GUI Readability

- Every clickable element is a `FlatButton(tk.Label)`. No native `tk.Button` is used.
- All colours and fonts come from `gui/theme.py`, with explicit `bg` and `fg` on every widget.
- The dark background, light text, and accent palette are designed for high contrast.
- Question prompts are 26pt, answer options are 20pt, and titles are 30pt.
- The window is resizable and centres content with generous spacing.

## Tests

```bash
python3 -m pytest
```

Tests cover question validation, JSON loading/saving, game state transitions,
pause/resume, scoring, and score persistence.
