"""In-process rate limiting for sensitive routes (api-contract §14).

Simple fixed-window counters keyed by (bucket, principal). Sufficient for the
single-instance controlled pilot; a shared store arrives only when measured
need justifies it (tech.md §22.8).
"""

import threading
import time
from collections import defaultdict

_lock = threading.Lock()
_hits: dict[str, list[float]] = defaultdict(list)


def check_rate(bucket: str, principal: str, limit_per_minute: int) -> bool:
    """Return True when the request is allowed, False when limited."""
    now = time.monotonic()
    key = f"{bucket}:{principal}"
    with _lock:
        window = [t for t in _hits[key] if now - t < 60.0]
        if len(window) >= limit_per_minute:
            _hits[key] = window
            return False
        window.append(now)
        _hits[key] = window
        return True
