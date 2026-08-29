"""Thin client for the official Fantasy Premier League API.

No API key or auth is required; these are the same public JSON endpoints
the fantasy.premierleague.com site itself calls. See docs/data-sources.md
for why this is the pipeline's primary source.
"""
from __future__ import annotations

import time
from typing import Any

import requests

BASE_URL = "https://fantasy.premierleague.com/api"

# A browser-like UA avoids being lumped in with default python-requests
# clients that some CDNs rate-limit more aggressively.
DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (compatible; fpl-stats-pipeline/1.0; "
        "+https://github.com/mzjmhpmc5f-max/Fpl_stats)"
    ),
    "Accept": "application/json",
}


class FPLAPIError(RuntimeError):
    pass


class FPLClient:
    def __init__(
        self,
        session: requests.Session | None = None,
        timeout: float = 15.0,
        max_retries: int = 3,
        retry_backoff: float = 1.5,
    ) -> None:
        self.session = session or requests.Session()
        self.session.headers.update(DEFAULT_HEADERS)
        self.timeout = timeout
        self.max_retries = max_retries
        self.retry_backoff = retry_backoff

    def _get(self, path: str) -> Any:
        url = f"{BASE_URL}{path}"
        last_error: Exception | None = None
        for attempt in range(1, self.max_retries + 1):
            try:
                response = self.session.get(url, timeout=self.timeout)
                response.raise_for_status()
                return response.json()
            except (requests.RequestException, ValueError) as exc:
                last_error = exc
                if attempt < self.max_retries:
                    time.sleep(self.retry_backoff * attempt)
        raise FPLAPIError(f"Failed to fetch {url} after {self.max_retries} attempts") from last_error

    def bootstrap_static(self) -> dict:
        """Teams, players (elements), and gameweeks (events) — season-to-date totals."""
        return self._get("/bootstrap-static/")

    def fixtures(self) -> list[dict]:
        """Full-season fixture list with FDR (team_h_difficulty / team_a_difficulty)."""
        return self._get("/fixtures/")

    def element_summary(self, element_id: int) -> dict:
        """Per-gameweek history (this season) and history_past (prior seasons) for one player."""
        return self._get(f"/element-summary/{element_id}/")
