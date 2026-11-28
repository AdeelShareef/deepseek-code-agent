"""Unit tests for the pure Space Fractions logic layer."""
from __future__ import annotations

import pytest

from game_logic import Game, GameState, Question, ScoreStore, load_questions


def make_questions(count: int = 4) -> list[Question]:
    return [
        Question(
            prompt=f"Question {index + 1}",
            options=("1/2", "1/3", "1/4"),
            answer="1/2",
            explanation="explanation",
            question_id=f"q{index + 1}",
        )
        for index in range(count)
    ]


def answer_all(game: Game, correct_count: int) -> Game:
    """Answer the first ``correct_count`` questions correctly and the rest wrong."""
    for question_number in range(game.total_questions):
        correct_index = game.current_options.index(game.current_question.answer)
        if question_number < correct_count:
            game.submit_answer(correct_index)
        else:
            wrong_index = next(i for i, _ in enumerate(game.current_options) if i != correct_index)
            game.submit_answer(wrong_index)
        game.next_question()
    return game


def test_questions_json_loads():
    questions = load_questions("questions.json")
    assert len(questions) == 10
    for question in questions:
        assert question.prompt
        assert question.answer in question.options
        assert question.explanation
        assert len(question.options) == len(set(question.options))


def test_game_starts_in_playing_state():
    game = Game(make_questions(4), seed=1)
    assert game.state is GameState.PLAYING
    assert game.total_questions == 4
    assert game.current_number == 1
    assert game.score == 0
    assert game.progress == 0.0


def test_correct_answer_increments_score_and_advances():
    game = Game(make_questions(4), seed=1)
    correct_index = game.current_options.index(game.current_question.answer)
    assert game.submit_answer(correct_index) is True
    assert game.score == 1
    assert game.answered is True
    game.next_question()
    assert game.current_number == 2
    assert game.answered is False


def test_incorrect_answer_does_not_increment_score():
    game = Game(make_questions(4), seed=1)
    correct_index = game.current_options.index(game.current_question.answer)
    wrong_index = next(i for i, _ in enumerate(game.current_options) if i != correct_index)
    assert game.submit_answer(wrong_index) is False
    assert game.score == 0
    assert game.last_answer_correct is False


def test_cannot_answer_twice_or_before_playing():
    game = Game(make_questions(2), seed=1)
    game.submit_answer(0)
    with pytest.raises(RuntimeError):
        game.submit_answer(0)

    game.pause()
    with pytest.raises(RuntimeError):
        game.submit_answer(0)


def test_pause_resume_state_machine():
    game = Game(make_questions(2), seed=1)
    game.pause()
    assert game.state is GameState.PAUSED
    game.resume()
    assert game.state is GameState.PLAYING


def test_game_over_after_last_question():
    game = Game(make_questions(2), seed=1)
    answer_all(game, 2)
    assert game.state is GameState.GAMEOVER
    assert game.score == 2
    assert game.percent == 100.0


def test_progress_and_last_question_flags():
    game = Game(make_questions(3), seed=1)
    assert game.progress == 0.0
    assert game.is_last_question is False

    correct_index = game.current_options.index(game.current_question.answer)
    game.submit_answer(correct_index)
    game.next_question()
    assert game.progress == pytest.approx(1 / 3)

    game.submit_answer(game.current_options.index(game.current_question.answer))
    game.next_question()
    assert game.current_number == 3
    assert game.is_last_question is True


def test_stars_are_derived_from_percent():
    assert answer_all(Game(make_questions(10), seed=1), 9).stars == 3
    assert answer_all(Game(make_questions(10), seed=1), 6).stars == 2
    assert answer_all(Game(make_questions(10), seed=1), 3).stars == 1
    assert answer_all(Game(make_questions(10), seed=1), 2).stars == 0


def test_score_store_keeps_best_five(tmp_path):
    store = ScoreStore(tmp_path / "scores.json", limit=5)
    assert store.load() == []
    for score in (4, 7, 5, 10, 6, 8):
        store.add(score, 10)

    best = store.load()
    assert len(best) == 5
    assert [record["score"] for record in best] == [10, 8, 7, 6, 5]


def test_score_store_rejects_invalid_pair(tmp_path):
    store = ScoreStore(tmp_path / "scores.json")
    with pytest.raises(ValueError):
        store.add(11, 10)
    with pytest.raises(ValueError):
        store.add(-1, 10)


def test_load_questions_rejects_invalid_file(tmp_path):
    bad_file = tmp_path / "bad_questions.json"
    bad_file.write_text(
        '[{"prompt": "1/2 + 1/2 =", "options": ["1", "2"], "answer": "3", "explanation": "bad"}]',
        encoding="utf-8",
    )
    with pytest.raises(ValueError):
        load_questions(bad_file)
