#!/usr/bin/env python3
"""retry_engine - Configurable retry with exponential backoff and jitter."""
import sys, time, random

class RetryConfig:
    def __init__(self, max_retries=3, base_delay=0.1, max_delay=10.0, backoff=2.0, jitter=True, retryable=None):
        self.max_retries = max_retries
        self.base_delay = base_delay
        self.max_delay = max_delay
        self.backoff = backoff
        self.jitter = jitter
        self.retryable = retryable or (lambda e: True)

def retry(func, config=None):
    config = config or RetryConfig()
    last_err = None
    for attempt in range(config.max_retries + 1):
        try:
            return func()
        except Exception as e:
            last_err = e
            if attempt == config.max_retries or not config.retryable(e):
                raise
            delay = min(config.base_delay * (config.backoff ** attempt), config.max_delay)
            if config.jitter:
                delay *= random.uniform(0.5, 1.5)
            time.sleep(delay)
    raise last_err

def test():
    calls = [0]
    def flaky():
        calls[0] += 1
        if calls[0] < 3: raise ValueError("not yet")
        return "ok"
    result = retry(flaky, RetryConfig(max_retries=5, base_delay=0.01, jitter=False))
    assert result == "ok"
    assert calls[0] == 3
    calls2 = [0]
    def always_fail():
        calls2[0] += 1
        raise RuntimeError("nope")
    try:
        retry(always_fail, RetryConfig(max_retries=2, base_delay=0.01, jitter=False))
        assert False
    except RuntimeError:
        assert calls2[0] == 3
    calls3 = [0]
    def type_fail():
        calls3[0] += 1
        raise TypeError("bad type")
    try:
        retry(type_fail, RetryConfig(max_retries=5, base_delay=0.01, retryable=lambda e: isinstance(e, ValueError)))
        assert False
    except TypeError:
        assert calls3[0] == 1
    print("retry_engine: all tests passed")

if __name__ == "__main__":
    test() if "--test" in sys.argv else print("Usage: retry_engine.py --test")
