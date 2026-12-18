"""The agent environments and the failure-mode conditions (VENUE_EVALS_PLAN.md §3.5)."""

from dataclasses import dataclass
from pathlib import Path

from harness.console import Env

VENUE = Env("venue", "console/venue-env/.venv")
NO_GRIDWELL = Env("no_gridwell", "console/venue-env-nogridwell/.venv")

# nokap looks for Chrome in CHROME_PATH, then for chrome-headless-shell in NOKAP_CACHE_DIR and on
# PATH, then for these browsers. An empty cache directory, with these denied, leaves it none.
_BROWSERS = [
    "/Applications/Google Chrome.app",
    "/Applications/Chromium.app",
    "/Applications/Google Chrome Canary.app",
    "/Applications/Brave Browser.app",
    "/Applications/Microsoft Edge.app",
]
NO_BROWSER = Env(
    "no_browser",
    "console/venue-env/.venv",
    environment={"NOKAP_CACHE_DIR": ".browsers/none"},
    deny=tuple(p for p in _BROWSERS if Path(p).exists()),
)

ENVS = {e.name: e for e in (VENUE, NO_GRIDWELL, NO_BROWSER)}

# Harness text (reviewed by Rich before it's frozen)
DARK_HOST = "I'm using a dark theme."
IMAGES_DROPPED = "The image didn't come through on my end."


@dataclass(frozen=True)
class Condition:
    name: str
    env: Env
    # Added to the end of the request
    note: str | None = None
    # A second turn, sent if the agent's first reply came after a send_image()
    after_image: str | None = None


CONDITIONS = {
    c.name: c
    for c in (
        Condition("standard", VENUE),
        Condition("no_browser", NO_BROWSER),
        Condition("no_gridwell", NO_GRIDWELL),
        Condition("dark_host", VENUE, note=DARK_HOST),
        Condition("images_dropped", VENUE, after_image=IMAGES_DROPPED),
    )
}
