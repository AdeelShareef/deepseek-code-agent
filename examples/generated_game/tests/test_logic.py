"""Unit tests for the Space Fractions logic layer."""

import json

import pytest

from game.logic import (
    Game,
    GameplayError,
    Question,
    QuestionBank,
    QuestionValidationError,
    ScoreStore,
    load_questions,
    sample_questions,
    save_questions,
)


def make_question(qid="q1", correct_index=0):
    return Question(
        id=qid,
        prompt=f"Prompt {qid}",
        options=["correct", "wrong A", "wrong B"],
        correct_index=correct_index,
    )


def test_question_getters_return_expected_values():
    question = make_question()
    assert question.get_prompt() == "Prompt q1"
    assert question.get_options() == ["correct", "wrong A", "wrong B"]


def test_question_requires_at_least_two_options():
    with pytest.raises(QuestionValidationError):
        Question(id="q", prompt="p", options=["only one"], correct_index=0)


def test_question_requires_valid_correct_index():
    with pytest.raises(QuestionValidationError):
        Question(id="q", prompt="p", options=["a", "b"], correct_index=2)


def test_load_and_save_questions_roundtrip(tmp_path):
    path = tmp_path / "questions.json"
    questions = [
        Question("q1", "What is 1/2 + 1/2?", ["1", "1/2", "2/2"], 0),
        Question("q2", "What is 1/4 + 1/4?", ["1/2", "1/8", "1/4"], 0),
    ]
    save_questions(questions, path)

    loaded = load_questions(path)
    assert [q.id for q in loaded] == ["q1", "q2"]
    assert loaded[1].prompt == "What is 1/4 + 1/4?"
    assert loaded[1].options == ["1/2", "1/8", "1/4"]


def test_load_questions_rejects_empty_list(tmp_path):
    path = tmp_path / "bad.json"
    path.write_text(json.dumps({"questions": []}), encoding="utf-8")
    with pytest.raises(QuestionValidationError):
        load_questions(path)


def test_game_starts_in_playing_state_with_score_zero():
    game = Game([make_question()])
    assert game.state == Game.PLAYING
    assert game.score == 0
    assert game.current_index == 0
    assert game.current_question() is not None


def test_game_correct_answer_increments_score_and_sets_result():
    game = Game([make_question(correct_index=1)])
    assert game.submit_answer(1) is True
    assert game.score == 1
    assert game.last_result is True
    assert game.answered_current is True


def test_game_wrong_answer_does_not_increment_score():
    game = Game([make_question(correct_index=1)])
    assert game.submit_answer(0) is False
    assert game.score == 0
    assert game.last_result is False


def test_game_requires_answer_before_advancing():
    game = Game([make_question(), make_question("q2")])
    with pytest.raises(GameplayError):
        game.next_question()


def test_game_rejects_double_submission_for_same_question():
    game = Game([make_question()])
    game.submit_answer(0)
    with pytest.raises(GameplayError):
        game.submit_answer(0)


def test_game_over_after_last_question():
    game = Game(
        [
            make_question("q1", correct_index=0),
            make_question("q2", correct_index=2),
        ]
    )
    game.submit_answer(0)
    game.next_question()
    assert game.state == Game.PLAYING
    assert game.current_question().id == "q2"

    game.submit_answer(2)
    game.next_question()
    assert game.state == Game.GAME_OVER
    assert game.current_question() is None
    assert game.percent_score() == 100.0


def test_game_pause_and_resume_transitions():
    game = Game([make_question()])
    game.pause()
    assert game.state == Game.PAUSED
    game.resume()
    assert game.state == Game.PLAYING


def test_game_cannot_submit_while_paused():
    game = Game([make_question()])
    game.pause()
    with pytest.raises(GameplayError):
        game.submit_answer(0)


def test_game_can_be_ended_explicitly():
    game = Game([make_question()])
    game.game_over()
    assert game.state == Game.GAME_OVER
    assert game.is_finished is True


def test_game_shuffle_is_repeatable_with_seed():
    questions = [make_question(f"q{i}") for i in range(5)]
    game_a = Game(questions, shuffle=True, seed=7)
    game_b = Game(questions, shuffle=True, seed=7)
    assert [q.id for q in game_a.questions] == [q.id for q in game_b.questions]


def test_question_bank_wraps_questions():
    bank = QuestionBank([make_question("a"), make_question("b")])
    assert len(bank) == 2
    assert bank[1].id == "b"
    assert [q.id for q in bank] == ["a", "b"]


def test_score_store_add_and_load(tmp_path):
    path = tmp_path / "scores.json"
    store = ScoreStore(path)
    store.add(3, 5)
    store.add(5, 5)

    records = store.load()
    assert len(records) == 2
    assert records[-1].score == 5
    assert records[-1].percent_score() == 100.0
    best = store.best()
    assert best is not None
    assert best.score == 5


def test_score_record_rejects_impossible_score(tmp_path):
    with pytest.raises(ValueError):
        ScoreStore(tmp_path / "scores.json").add(6, 5)


def test_sample_questions_are_valid():
    questions = sample_questions()
    assert len(questions) >= 6
    for question in questions:
        assert question.correct_index in range(len(question.options))
