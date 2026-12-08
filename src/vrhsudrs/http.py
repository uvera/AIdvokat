"""Polite HTTP client: fixed delay with jitter, retries with backoff."""

from __future__ import annotations

import logging
import random
import time

import httpx

from . import config

log = logging.getLogger(__name__)

RETRY_STATUS = {429, 500, 502, 503, 504}
MAX_DELAY = 10.0  # adaptive slow-down ceiling (seconds between requests)


class FetchError(Exception):
    pass


class Client:
    def __init__(self, delay: float = config.DELAY, max_attempts: int = 6,
                 cookies: dict[str, str] | None = None):
        self.delay = delay
        self.base_delay = delay
        self.max_delay = max(delay, MAX_DELAY)
        self.max_attempts = max_attempts
        self._last = 0.0
        self.requests = 0
        self._c = httpx.Client(
            http2=True,
            timeout=httpx.Timeout(120, connect=20),
            follow_redirects=True,
            headers={
                "User-Agent": config.USER_AGENT,
                "Accept-Language": "sr,en;q=0.5",
            },
            cookies=cookies,
        )

    def _wait(self) -> None:
        target = self._last + max(0.0, self.delay + random.uniform(-0.4, 0.4) * min(self.delay, 1))
        now = time.monotonic()
        if target > now:
            time.sleep(target - now)

    def _slow_down(self) -> None:
        """Server errors: double the gap between requests (up to max_delay)."""
        new = min(self.max_delay, self.delay * 2)
        if new > self.delay:
            log.info("slowing down: %.1fs -> %.1fs between requests", self.delay, new)
            self.delay = new

    def _recover(self) -> None:
        """Each success brings the gap 10% back toward the base delay."""
        if self.delay > self.base_delay:
            self.delay = max(self.base_delay, self.delay * 0.9)

    def request(self, method: str, url: str, *, attempts: int | None = None,
                **kw) -> httpx.Response:
        err: Exception | None = None
        attempts = attempts or self.max_attempts
        for attempt in range(attempts):
            self._wait()
            try:
                r = self._c.request(method, url, **kw)
            except httpx.TransportError as e:
                err = e
                wait = min(300, 10 * 2**attempt)
                log.warning("%s %s -> %r; retry in %ss", method, url, e, wait)
                time.sleep(wait)
                continue
            finally:
                self._last = time.monotonic()
                self.requests += 1
            if r.status_code in RETRY_STATUS:
                self._slow_down()
                ra = r.headers.get("Retry-After", "")
                wait = int(ra) if ra.isdigit() else min(600, 15 * 2**attempt)
                log.warning("%s %s -> %s; retry in %ss", method, url, r.status_code, wait)
                err = FetchError(f"HTTP {r.status_code}")
                time.sleep(wait)
                continue
            self._recover()
            return r
        raise FetchError(f"{method} {url} failed after {attempts} attempts: {err}")

    def get(self, url: str, **kw) -> httpx.Response:
        return self.request("GET", url, **kw)

    def head(self, url: str, **kw) -> httpx.Response:
        return self.request("HEAD", url, **kw)

    def close(self) -> None:
        self._c.close()
