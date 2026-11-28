"""Desktop application entry point for Space Fractions."""
from __future__ import annotations

import tkinter as tk

from gui import theme
from gui.screens import (
    EndScreen,
    GameScreen,
    HelpScreen,
    IntroScreen,
    MainMenuScreen,
    PauseScreen,
    ScoresScreen,
)
from gui.widgets import Router, Starfield
from game_logic import ScoreStore, load_questions


def run() -> None:
    root = tk.Tk()
    root.title("Space Fractions")
    root.geometry(theme.WINDOW_SIZE)
    root.minsize(*theme.WINDOW_MIN)
    root.configure(bg=theme.BG)

    starfield = Starfield(root)
    starfield.pack(fill="both", expand=True)
    starfield.start()

    router = Router(starfield)
    score_store = ScoreStore("scores.json")
    questions = load_questions("questions.json")

    def clear_texts():
        starfield.clear_texts()

    def show_intro_texts():
        clear_texts()
        starfield.add_text(
            "SPACE FRACTIONS",
            relx=0.5,
            rely=0.08,
            dy=0,
            size=theme.TITLE,
            bold=True,
            color=theme.TEXT,
        )

    def show_menu_texts():
        clear_texts()
        starfield.add_text(
            "SPACE FRACTIONS",
            relx=0.5,
            rely=0.07,
            dy=0,
            size=theme.TITLE,
            bold=True,
            color=theme.TEXT,
        )
        starfield.add_text(
            "Mission Control",
            relx=0.5,
            rely=0.15,
            dy=0,
            size=theme.H2,
            bold=False,
            color=theme.MUTED,
        )

    def show_pause_texts():
        clear_texts()
        starfield.add_text(
            "PAUSED",
            relx=0.5,
            rely=0.08,
            dy=0,
            size=theme.TITLE,
            bold=True,
            color=theme.GOLD,
        )

    def show_end_texts():
        clear_texts()
        starfield.add_text(
            "MISSION COMPLETE",
            relx=0.5,
            rely=0.07,
            dy=0,
            size=theme.TITLE,
            bold=True,
            color=theme.GOLD,
        )

    def show_scores_texts():
        clear_texts()
        starfield.add_text(
            "MISSION ARCHIVE",
            relx=0.5,
            rely=0.08,
            dy=0,
            size=theme.H1,
            bold=True,
            color=theme.ACCENT,
        )

    def show_help_texts():
        clear_texts()
        starfield.add_text(
            "FLIGHT MANUAL",
            relx=0.5,
            rely=0.08,
            dy=0,
            size=theme.H1,
            bold=True,
            color=theme.ACCENT,
        )

    def show_game_texts():
        clear_texts()

    def show_menu():
        router.show("main_menu")

    def start_mission():
        game_screen.start_new_game(questions)

    def show_end(score, total):
        score_store.add(score, total)
        end_screen.set_result(score, total)
        router.show("end")

    end_screen = EndScreen(
        starfield,
        on_play_again=start_mission,
        on_main_menu=show_menu,
    )

    game_screen = GameScreen(
        starfield,
        router=router,
        root=root,
        score_store=score_store,
        on_game_over=show_end,
        on_quit_to_menu=show_menu,
    )

    pause_screen = PauseScreen(
        starfield,
        on_resume=game_screen.resume,
        on_quit_to_menu=game_screen.quit_to_menu,
    )

    intro_screen = IntroScreen(starfield, on_start=show_menu)
    main_menu_screen = MainMenuScreen(
        starfield,
        on_play=start_mission,
        on_scores=lambda: router.show("scores"),
        on_help=lambda: router.show("help"),
        on_quit=root.destroy,
    )
    scores_screen = ScoresScreen(starfield, score_store=score_store, on_back=show_menu)
    help_screen = HelpScreen(starfield, on_back=show_menu)

    router.add("intro", intro_screen.card, on_show=show_intro_texts)
    router.add("main_menu", main_menu_screen.card, on_show=show_menu_texts)
    router.add("game", game_screen.card, on_show=lambda: (show_game_texts(), game_screen.activate()))
    router.add("paused", pause_screen.card, on_show=show_pause_texts)
    router.add("end", end_screen.card, on_show=show_end_texts)
    router.add("scores", scores_screen.card, on_show=show_scores_texts)
    router.add("help", help_screen.card, on_show=show_help_texts)

    router.show("intro")
    root.mainloop()


if __name__ == "__main__":
    run()
