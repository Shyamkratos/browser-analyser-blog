"""Retry logic with exponential backoff."""

import asyncio
import functools
from typing import Any, Callable, Optional, TypeVar

from src.utils.logger import get_logger

logger = get_logger(__name__)

F = TypeVar("F", bound=Callable[..., Any])


def with_retry(
    max_attempts: int = 3,
    base_delay: float = 1.0,
    max_delay: float = 60.0,
    exceptions: tuple[type[Exception], ...] = (Exception,),
) -> Callable[[F], F]:
    """Decorator to retry async or sync functions with exponential backoff."""

    def decorator(func: F) -> F:
        @functools.wraps(func)
        async def async_wrapper(*args: Any, **kwargs: Any) -> Any:
            last_exc: Optional[Exception] = None
            delay = base_delay
            for attempt in range(1, max_attempts + 1):
                try:
                    return await func(*args, **kwargs)
                except exceptions as e:
                    last_exc = e
                    if attempt == max_attempts:
                        raise
                    logger.warning(
                        "Retry %s/%s after %s: %s",
                        attempt,
                        max_attempts,
                        type(e).__name__,
                        str(e),
                    )
                    await asyncio.sleep(min(delay, max_delay))
                    delay *= 2
            raise last_exc or RuntimeError("Retries exhausted")

        @functools.wraps(func)
        def sync_wrapper(*args: Any, **kwargs: Any) -> Any:
            last_exc: Optional[Exception] = None
            delay = base_delay
            for attempt in range(1, max_attempts + 1):
                try:
                    return func(*args, **kwargs)
                except exceptions as e:
                    last_exc = e
                    if attempt == max_attempts:
                        raise
                    logger.warning(
                        "Retry %s/%s after %s: %s",
                        attempt,
                        max_attempts,
                        type(e).__name__,
                        str(e),
                    )
                    import time
                    time.sleep(min(delay, max_delay))
                    delay *= 2
            raise last_exc or RuntimeError("Retries exhausted")

        if asyncio.iscoroutinefunction(func):
            return async_wrapper  # type: ignore
        return sync_wrapper  # type: ignore

    return decorator
