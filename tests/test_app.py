"""Press both buttons without a key, with a working model, and with a failing one."""

import json
from pathlib import Path
from types import SimpleNamespace

import anthropic
import pytest
from streamlit.testing.v1 import AppTest

import agent

APP = str(Path(__file__).parent.parent / "app.py")
BUTTONS = [0, 1]


def click(button):
    app = AppTest.from_file(APP, default_timeout=60).run()
    assert not app.exception
    app.button[button].click().run()
    assert not app.exception, app.exception[0].value
    return app


def use_model(monkeypatch, create):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test")
    monkeypatch.setattr(agent, "client", SimpleNamespace(messages=SimpleNamespace(create=create)))


@pytest.mark.parametrize("button", BUTTONS)
def test_missing_key_shows_a_message(monkeypatch, button):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "")
    assert "API key" in click(button).info[0].value


@pytest.mark.parametrize("button", BUTTONS)
def test_email_is_shown(monkeypatch, button):
    reply = json.dumps({"passes": True, "issues": [], "revised_email": "Subject: Hello\n\nTest body"})
    use_model(monkeypatch, lambda **_: SimpleNamespace(content=[SimpleNamespace(text=reply)]))
    app = click(button)
    assert not app.error
    assert "Test body" in " ".join(str(e.proto.body) for e in app.get("html"))


@pytest.mark.parametrize("button", BUTTONS)
def test_api_failure_shows_a_message(monkeypatch, button):
    def fail(**_):
        raise anthropic.APIError.__new__(anthropic.APIError)

    use_model(monkeypatch, fail)
    assert "could not be generated" in click(button).error[0].value
