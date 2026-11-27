"""LLM clients: the real DeepSeek client and a free scripted MockClient."""
import json
import os
from dataclasses import dataclass, field

DEFAULT_MODEL = "deepseek-v4-pro"
BASE_URL = "https://api.deepseek.com"


@dataclass
class Reply:
    content: str = ""
    reasoning: str = ""
    tool_calls: list = field(default_factory=list)   # [{"id","name","arguments"(json str)}]
    usage: dict = field(default_factory=dict)


class DeepSeekClient:
    def __init__(self, api_key: str, model: str = DEFAULT_MODEL, max_tokens: int = 16000):
        from openai import OpenAI  # imported lazily so tests/mock need no network libs
        if not api_key:
            raise ValueError("DeepSeek API key is missing")
        self.client = OpenAI(api_key=api_key, base_url=BASE_URL, timeout=300)
        self.model, self.max_tokens = model, max_tokens

    def chat(self, messages, tools) -> Reply:
        r = self.client.chat.completions.create(
            model=self.model, messages=messages, tools=tools, max_tokens=self.max_tokens)
        m = r.choices[0].message
        calls = [{"id": c.id, "name": c.function.name, "arguments": c.function.arguments}
                 for c in (m.tool_calls or [])]
        u = r.usage
        usage = {k: getattr(u, k, 0) or 0 for k in
                 ("prompt_tokens", "completion_tokens", "prompt_cache_hit_tokens", "prompt_cache_miss_tokens")}
        return Reply(content=m.content or "", reasoning=getattr(m, "reasoning_content", "") or "",
                     tool_calls=calls, usage=usage)


def _call(i, name, **args):
    return {"id": f"mock_{i}", "name": name, "arguments": json.dumps(args)}


MOCK_LOGIC = '''from fractions import Fraction
import random

class Question:
    def __init__(self, prompt, options, answer):
        self.prompt, self.options, self.answer = prompt, options, answer

def make_question(rng=random):
    a, b = Fraction(rng.randint(1, 4), 5), Fraction(rng.randint(1, 4), 5)
    right = a + b
    wrong = {right + Fraction(1, 5), right - Fraction(1, 10), right * 2}
    options = [str(right)] + [str(w) for w in wrong if w != right][:3]
    rng.shuffle(options)
    return Question(f"What is {a} + {b}?", options, str(right))

class Game:
    PLAYING, PAUSED, GAME_OVER = "Playing", "Paused", "GameOver"
    def __init__(self, total=5):
        self.total, self.score, self.asked, self.state = total, 0, 0, self.PLAYING
        self.current = make_question()
    def submit(self, option):
        correct = option == self.current.answer
        self.score += correct
        self.asked += 1
        if self.asked >= self.total:
            self.state = self.GAME_OVER
        else:
            self.current = make_question()
        return correct
    def pause(self):
        if self.state == self.PLAYING: self.state = self.PAUSED
    def resume(self):
        if self.state == self.PAUSED: self.state = self.PLAYING
'''

MOCK_TEST = '''from fractions_game.logic import Game, make_question

def test_question_has_correct_option():
    q = make_question()
    assert q.answer in q.options

def test_game_over_after_total():
    g = Game(total=2)
    g.submit(g.current.answer)
    g.submit("wrong")
    assert g.state == Game.GAME_OVER and g.score == 1

def test_pause_resume():
    g = Game()
    g.pause(); assert g.state == Game.PAUSED
    g.resume(); assert g.state == Game.PLAYING
'''


class MockClient:
    """Plays a fixed script so the loop, tools and GUI can be tested for free."""
    def __init__(self):
        self.step = 0

    def chat(self, messages, tools) -> Reply:
        script = [
            [_call(1, "write_file", path="fractions_game/__init__.py", content=""),
             _call(2, "write_file", path="fractions_game/logic.py", content=MOCK_LOGIC)],
            [_call(3, "write_file", path="tests/test_logic.py", content=MOCK_TEST),
             _call(4, "write_file", path="requirements.txt", content="pytest\n"),
             _call(5, "write_file", path="README.md", content="# Space Fractions (mock output)\n")],
            [_call(6, "run_tests")],
            [_call(7, "finish", summary="Mock project generated and tests pass.")],
        ]
        calls = script[min(self.step, len(script) - 1)]
        self.step += 1
        return Reply(content="(mock)", tool_calls=calls,
                     usage={"prompt_tokens": 3000, "prompt_cache_hit_tokens": 0, "completion_tokens": 400})
