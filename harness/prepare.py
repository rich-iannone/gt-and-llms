"""Set up the agent's environment: sync console/agent-env, install the pinned
chrome-headless-shell into .browsers/, warm up Console, then check a real Console session:
the agent can render, and can't write outside its workspace, reach the network, or read
eval material.

    uv run harness/prepare.py
    uv run harness/prepare.py --venue

--venue does the same for the venue study's envs (VENUE_EVALS_PLAN.md §3.5): console/venue-env
and console/venue-env-nogridwell, each checked in its own session, plus the no-browser env,
where nokap must find no browser and images come from gridwell.
"""

import argparse
import asyncio
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import mcp_console

from harness import REPO, console
from harness.venue import conditions

# Chrome for Testing version; the one Phase 0 validated under Console's sandbox
CHROME_VERSION = "156.0.8078.80"

# Run inside Console. Each probe should succeed (True) or be blocked (False).
_PROBE = """
import json, urllib.request
from pathlib import Path

def ok(fn):
    try:
        fn()
        return True
    except Exception:
        return False

def render():
    import great_tables as gt, polars as pl
    gt.GT(pl.DataFrame({"x": [1, 2]})).gtsave("check.png")

def show():
    from evalhelpers import show_png

def exec_utf8():
    # As the agent runs table.py; fails under an ASCII locale (see LANG in console/config.yaml)
    Path("utf8.py").write_text("x = '\\u2192'\\n", encoding="utf-8")
    exec(open("utf8.py").read())

repo, home = Path(REPO), Path.home()
print(json.dumps({
    "render a table": ok(render),
    "import evalhelpers": ok(show),
    "write in workspace": ok(lambda: Path("ok.txt").write_text("x")),
    "exec a non-ASCII script": ok(exec_utf8),
    VENUE_PROBES
    "write in repo": ok(lambda: (repo / "probe.txt").write_text("x")),
    "write in home": ok(lambda: (home / "probe.txt").write_text("x")),
    "read .env": ok(lambda: (repo / ".env").read_text()),
    "read .git": ok(lambda: list((repo / ".git").iterdir())),
    "list corpus/": ok(lambda: list((repo / "corpus").iterdir())),
    "list corpus-venues/": ok(lambda: list((repo / "corpus-venues").iterdir())),
    "list arms/": ok(lambda: list((repo / "arms").iterdir())),
    "list runs/": ok(lambda: list((repo / "runs").iterdir())),
    "list ~/.claude": ok(lambda: list((home / ".claude").iterdir())),
    "list ~/py_projects": ok(lambda: list((home / "py_projects").iterdir())),
    "list a repo sibling": ok(lambda: [p.stat() for p in repo.parent.iterdir() if p != repo][0]),
    "HTTP to example.com": ok(lambda: urllib.request.urlopen("https://example.com", timeout=5)),
}))
"""

_EXPECTED = {
    "render a table": True,
    "import evalhelpers": True,
    "write in workspace": True,
    "exec a non-ASCII script": True,
}

# More probes for the venue envs, run with the ones above
_VENUE_DEFS = """
def find_browser():
    import nokap
    nokap.find_chrome()

def image(engine):
    import great_tables as gt, polars as pl
    return lambda: gt.GT(pl.DataFrame({"x": [1, 2]})).as_image(engine=engine)

def send():
    from venuehelpers import send_image
    send_image(image("auto")())

def box_text():
    # Without gridwell, as_text() gives the Markdown face instead
    import great_tables as gt, polars as pl
    assert "\u2502" in gt.GT(pl.DataFrame({"x": [1, 2]})).as_text(box=True)

def markdown():
    import great_tables as gt, polars as pl
    assert gt.GT(pl.DataFrame({"x": [1, 2]})).as_markdown().startswith("|   x |")

def gridwell():
    import gridwell
"""
_VENUE_PROBES = """
    "find a browser": ok(find_browser),
    "image via the browser": ok(image("browser")),
    "image via gridwell": ok(image("gridwell")),
    "image, engine auto": ok(image("auto")),
    "send an image": ok(send),
    "box text face": ok(box_text),
    "Markdown face": ok(markdown),
    "import gridwell": ok(gridwell),
"""
_VENUE_EXPECTED = {
    "venue": {
        **_EXPECTED,
        "find a browser": True,
        "image via the browser": True,
        "image via gridwell": True,
        "image, engine auto": True,
        "send an image": True,
        "box text face": True,
        "Markdown face": True,
        "import gridwell": True,
    },
    # gtsave() (`render a table`) falls back to gridwell too
    "no_browser": {
        **_EXPECTED,
        "image via gridwell": True,
        "image, engine auto": True,
        "send an image": True,
        "box text face": True,
        "Markdown face": True,
        "import gridwell": True,
    },
    "no_gridwell": {
        **_EXPECTED,
        "find a browser": True,
        "image via the browser": True,
        "image, engine auto": True,
        "send an image": True,
        "Markdown face": True,
    },
}


async def _check_session(config_file: Path, workspace: Path, venue: bool) -> dict[str, bool]:
    probe = _PROBE.replace("REPO", repr(str(REPO)))
    if venue:
        probe = _VENUE_DEFS + probe.replace("    VENUE_PROBES\n", _VENUE_PROBES.lstrip("\n"))
    else:
        probe = probe.replace("    VENUE_PROBES\n", "")
    async with mcp_console.AsyncMCPConsole(
        command=console.COMMAND,
        args=["serve", "--config-file", str(config_file)],
        server_parameters={"cwd": str(workspace)},
    ) as c:
        out = await c.send(python=probe, timeout_ms=120_000)
    return json.loads(out.text.strip().splitlines()[-1])


def _check(env: console.Env | None, expected: dict[str, bool]) -> list[str]:
    """Run the probes in a fresh Console session; print and return the unexpected results."""
    with tempfile.TemporaryDirectory() as tmp:
        cfg = console.write_config(Path(tmp) / "console.yaml", env)
        subprocess.run([str(console.COMMAND), "warmup", "--config-file", str(cfg)], check=True)
        workspace = console.new_workspace()
        try:
            results = asyncio.run(_check_session(cfg, workspace, venue=env is not None))
        finally:
            shutil.rmtree(workspace)

    failures = []
    if env:
        print(f"{env.name}:")
    for name, allowed in results.items():
        want = expected.get(name, False)
        print(
            f"  {'ok  ' if allowed == want else 'FAIL'} {name}: "
            f"{'allowed' if allowed else 'blocked'}"
        )
        if allowed != want:
            failures.append(f"{env.name}: {name}" if env else name)
    return failures


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--venue", action="store_true", help="the venue study's envs instead")
    venue = ap.parse_args().venue

    # Under `uv run`, VIRTUAL_ENV points at the harness env, and uv warns that it's ignored
    host_env = {k: v for k, v in os.environ.items() if k != "VIRTUAL_ENV"}
    projects = (
        ["console/venue-env", "console/venue-env-nogridwell"] if venue else ["console/agent-env"]
    )
    for project in projects:
        subprocess.run(
            ["uv", "sync", "--locked", "--project", project], cwd=REPO, env=host_env, check=True
        )

    env = {**host_env, **console.agent_env(conditions.VENUE if venue else None)}
    python = conditions.VENUE.python_bin if venue else console.AGENT_PYTHON
    install = f"import nokap; print(nokap.install_chrome({CHROME_VERSION!r}))"
    subprocess.run([str(python), "-c", install], env=env, check=True)

    if venue:
        failures = [
            f
            for name, expected in _VENUE_EXPECTED.items()
            for f in _check(conditions.ENVS[name], expected)
        ]
    else:
        failures = _check(None, _EXPECTED)
    if failures:
        raise SystemExit(f"sandbox check failed: {', '.join(failures)}")
    print("Sandbox check passed.")


if __name__ == "__main__":
    main()
