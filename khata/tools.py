"""Decorators that add behaviour to any function."""
import functools
import logging
import time

log = logging.getLogger("khata")


def timed(func):
    """Log how long a function takes."""
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        start = time.perf_counter()
        try:
            return func(*args, **kwargs)
        finally:
            log.info("%s took %.0f ms", func.__name__, (time.perf_counter() - start) * 1000)
    return wrapper


def retry(times: int, on: type[Exception], wait: float = 0.5):
    """Try again when a call fails with the given error."""
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            for attempt in range(1, times + 1):
                try:
                    return func(*args, **kwargs)
                except on:
                    if attempt == times:
                        raise
                    time.sleep(wait)
        return wrapper
    return decorator
