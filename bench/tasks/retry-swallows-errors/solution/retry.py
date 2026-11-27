import functools
import time


def retry(times=3, base_delay=0.1, exceptions=(Exception,), sleep=time.sleep):
    """Retry decorator.

    Calls the wrapped function up to `times` attempts in total. After a failed
    attempt i (0-based) it waits base_delay * 2**i seconds: 0.1, 0.2, 0.4, ...
    It does not wait after the final attempt. Only exceptions listed in
    `exceptions` are retried; anything else propagates immediately. If every
    attempt fails, the last exception is re-raised. The wrapper preserves the
    wrapped function's name and docstring.
    """

    def deco(fn):
        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            for i in range(times):
                try:
                    return fn(*args, **kwargs)
                except exceptions:
                    if i == times - 1:
                        raise
                    sleep(base_delay * 2 ** i)

        return wrapper

    return deco
