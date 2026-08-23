import pytest

from app.agents.agent_base import (
    call_with_backoff, PermanentAPIError, TransientAPIError,
)


def test_retries_transient_then_succeeds():
    calls = {"n": 0}
    sleeps = []

    def flaky():
        calls["n"] += 1
        if calls["n"] < 3:
            raise TransientAPIError("rate limited")
        return "ok"

    result = call_with_backoff(
        flaky, agent_name="test", model="test-model",
        max_retries=5, base_delay=0.01, sleep_fn=sleeps.append,
    )
    assert result.raw_text == "ok"
    assert calls["n"] == 3
    assert len(sleeps) == 2


def test_permanent_error_not_retried():
    calls = {"n": 0}

    def always_permanent():
        calls["n"] += 1
        raise PermanentAPIError("bad auth")

    with pytest.raises(PermanentAPIError):
        call_with_backoff(always_permanent, agent_name="test", model="m",
                           max_retries=5, base_delay=0.01, sleep_fn=lambda s: None)
    assert calls["n"] == 1


def test_exhausts_retries_and_raises_transient():
    def always_transient():
        raise TransientAPIError("still limited")

    with pytest.raises(TransientAPIError):
        call_with_backoff(always_transient, agent_name="test", model="m",
                           max_retries=3, base_delay=0.01, sleep_fn=lambda s: None)
