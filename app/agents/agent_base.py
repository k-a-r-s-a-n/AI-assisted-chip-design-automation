"""Shared agent abstractions: retry/backoff wrapper and error classification."""
from __future__ import annotations

import time
import random
from dataclasses import dataclass
from typing import Callable, Optional


class PermanentAPIError(Exception):
    """Non-retryable error (bad auth, invalid API key)."""


class TransientAPIError(Exception):
    """Retryable error (rate limit, timeout, 5xx)."""


@dataclass
class AgentResponse:
    raw_text: str
    model: str
    agent_name: str
    latency_seconds: float


def call_with_backoff(
    fn: Callable[[], str],
    agent_name: str,
    model: str,
    max_retries: int = 4,
    base_delay: float = 1.0,
    max_delay: float = 10.0,
    sleep_fn: Optional[Callable[[float], None]] = None,
) -> AgentResponse:
    sleep_fn = sleep_fn or time.sleep
    attempt = 0
    last_err: Optional[Exception] = None
    start = time.time()
    while attempt < max_retries:
        try:
            text = fn()
            return AgentResponse(
                raw_text=text,
                model=model,
                agent_name=agent_name,
                latency_seconds=time.time() - start,
            )
        except PermanentAPIError:
            raise
        except TransientAPIError as e:
            last_err = e
            attempt += 1
            if attempt >= max_retries:
                break
            delay = min(max_delay, base_delay * (2 ** (attempt - 1)))
            delay += random.uniform(0, 0.5)
            sleep_fn(delay)
    raise TransientAPIError(
        f"{agent_name}: exhausted {max_retries} retries. Last error: {last_err}"
    )


class BaseAgent:
    name = "base"
    model = "unknown"

    def __init__(self, mock_mode: bool = False):
        self.mock_mode = mock_mode

    def generate(self, *args, **kwargs) -> AgentResponse:
        raise NotImplementedError