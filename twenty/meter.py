import contextvars
import time
from contextlib import contextmanager

_calls = contextvars.ContextVar("calls", default=None)


@contextmanager
def recording():
    found = []
    token = _calls.set(found)
    try:
        yield found
    finally:
        _calls.reset(token)


@contextmanager
def call():
    record = {"seconds": 0.0, "input": 0, "output": 0}
    started = time.perf_counter()
    try:
        yield record
    finally:
        record["seconds"] = time.perf_counter() - started
        found = _calls.get()
        if found is not None:
            found.append(record)
