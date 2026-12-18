"""Request one site and decide whether it is up."""

import time
import urllib.error
import urllib.request
from dataclasses import dataclass

USER_AGENT = "uptime-monitor/1.0"
MAX_BODY_BYTES = 1_000_000


@dataclass
class Result:
    ok: bool
    ms: int | None = None
    error: str | None = None


def check_once(site: dict) -> Result:
    request = urllib.request.Request(site["url"], headers={"User-Agent": USER_AGENT})
    started = time.perf_counter()
    try:
        with urllib.request.urlopen(request, timeout=site.get("timeout", 10)) as response:
            body = response.read(MAX_BODY_BYTES)
    except urllib.error.HTTPError as exc:  # 4xx and 5xx answers
        return Result(ok=False, error=f"HTTP {exc.code}")
    except TimeoutError:
        return Result(ok=False, error="Timed out")
    except urllib.error.URLError as exc:  # DNS, TLS, refused connection
        if isinstance(exc.reason, TimeoutError):
            return Result(ok=False, error="Timed out")
        reason = getattr(exc.reason, "strerror", None) or exc.reason
        return Result(ok=False, error=f"Connection failed: {reason}")
    except Exception as exc:  # one odd server must not stop the other checks
        return Result(ok=False, error=f"Connection failed: {type(exc).__name__}")

    ms = round((time.perf_counter() - started) * 1000)

    # A hosting error page can answer 200, so a site may also require some text.
    keyword = site.get("keyword")
    if keyword and keyword not in body.decode("utf-8", errors="replace"):
        return Result(ok=False, ms=ms, error=f"Text not found: {keyword}")
    return Result(ok=True, ms=ms)


def check(site: dict, attempts: int = 3, wait: float = 5) -> Result:
    """Retry before reporting a failure, so one lost packet is not an outage."""
    for attempt in range(1, attempts + 1):
        result = check_once(site)
        if result.ok or attempt == attempts:
            return result
        time.sleep(wait)
    raise ValueError("attempts must be at least 1")
