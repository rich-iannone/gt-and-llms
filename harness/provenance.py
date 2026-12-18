"""Versions and hashes recorded with every trial (plan §4.5)."""

import hashlib
import json
import os
import subprocess
from importlib.metadata import version

from harness import REPO
from harness.console import AGENT_PYTHON, Env, agent_env

_AGENT_PROBE = """
import json, subprocess
from importlib.metadata import version
from importlib.metadata import PackageNotFoundError
import nokap
pkgs = ["great-tables", "nokap", "polars", "pandas", "numpy", "matplotlib", "multimark", "gridwell"]
def ver(p):
    try:
        return version(p)
    except PackageNotFoundError:
        return None
try:
    chrome = nokap.find_chrome()
    out = subprocess.run([chrome, "--version"], capture_output=True, text=True, timeout=30)
    chrome_version = out.stdout.strip()
except nokap.ChromeNotFoundError:
    chrome = chrome_version = None
print(json.dumps({
    "packages": {p: v for p in pkgs if (v := ver(p))},
    "chrome_path": chrome,
    "chrome_version": chrome_version,
}))
"""


def _sha256(path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=REPO, capture_output=True, text=True, check=True
    ).stdout.strip()


def collect(agent: Env | None = None) -> dict:
    """The versions and hashes, for the first study's agent env or another (`agent`). The
    probe runs outside the sandbox, so for the no-browser env it still finds a browser."""
    env = {**os.environ, **agent_env(agent)}
    env.pop("CHROME_PATH", None)
    probe = subprocess.run(
        [str(agent.python_bin if agent else AGENT_PYTHON), "-c", _AGENT_PROBE],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    if probe.returncode != 0:
        raise SystemExit(f"agent env probe failed (run harness/prepare.py?):\n{probe.stderr}")
    return {
        "repo_sha": _git("rev-parse", "HEAD"),
        "repo_dirty": bool(_git("status", "--porcelain")),
        "harness": {p: version(p) for p in ("chatlas", "mcp-console", "anthropic")},
        "agent": json.loads(probe.stdout),
        "agent_env": agent.name if agent else "agent",
        "agent_lock_sha256": _sha256(
            agent.lockfile if agent else REPO / "console/agent-env/uv.lock"
        ),
        "harness_lock_sha256": _sha256(REPO / "uv.lock"),
        "console_config_sha256": _sha256(REPO / "console/config.yaml"),
    }
