"""One venue trial: a fresh workspace and Console session, one chatlas conversation of one or
more turns (VENUE_EVALS_PLAN.md §3).

The first turn is the item's request (with the condition's note, if any). If the condition
drops images and the first reply came after a send_image(), the next turn says so. Then the
item's `follow_up` turns are sent, in order, each after the reply before it.

Trial directory layout, as in the first study (harness/trial.py), with in the workspace:

    outbox/               the images sent with send_image(), and their records
    report.docx, ...      a file the venue delivers (Word, email)
    skills/, skill/       the arm's skills
"""

import asyncio
import json
import re
import shutil
import time
from datetime import UTC, datetime
from pathlib import Path

from chatlas import ChatAnthropic

from harness import console
from harness.corpus import DATA
from harness.provenance import _sha256
from harness.trial import BudgetExceeded, Settings, _is_image
from harness.venue.arms import Arm
from harness.venue.conditions import Condition
from harness.venue.corpus import Item

# A skill file named in the agent's code: skills/<name>/<path> (skills_loaded) or skill/<path>
# (skill_injected)
_SKILL_PATH = re.compile(r"\bskills?/(?:[\w.-]+/)*[\w.-]+")


def _setup(arm: Arm, item: Item) -> Path:
    workspace = console.new_workspace()
    (workspace / "data").mkdir()
    for name in item.data:
        shutil.copy(DATA / name, workspace / "data")
    arm.populate(workspace)
    return workspace


def sent_images(workspace: Path) -> list[str]:
    return sorted(p.name for p in (workspace / "outbox").glob("*") if p.suffix != ".json")


def skill_reads(turns: list[dict]) -> list[dict]:
    """The skill paths each tool call's code names, in order: [{"call", "turn", "paths"}].
    `call` counts the send calls from 1 and `turn` the user turns from 1. Read from the code
    the agent sent, so a path built up in pieces isn't seen."""
    out, call, user_turn = [], 0, 0
    for turn in turns:
        if turn["role"] == "user" and any(
            c.get("content_type") == "text" for c in turn["contents"]
        ):
            user_turn += 1
        for c in turn["contents"]:
            if c.get("content_type") != "tool_request":
                continue
            call += 1
            code = (c.get("arguments") or {}).get("python") or ""
            paths = sorted(set(_SKILL_PATH.findall(code)))
            if paths:
                out.append({"call": call, "turn": user_turn, "paths": paths})
    return out


async def run(
    trial_dir: Path,
    arm: Arm,
    item: Item,
    condition: Condition,
    repeat: int,
    settings: Settings,
    provenance: dict,
) -> dict:
    workspace = _setup(arm, item)
    config_file = console.write_config(trial_dir / "console.yaml", condition.env)

    chat = ChatAnthropic(
        model=settings.model, system_prompt=arm.system_prompt, max_tokens=settings.max_tokens
    )
    tool_calls = 0
    images = 0

    def on_request(_req):
        nonlocal tool_calls
        tool_calls += 1
        if tool_calls > settings.max_tool_calls:
            raise BudgetExceeded(f"tool-call budget of {settings.max_tool_calls} exceeded")

    def on_result(res):
        nonlocal images
        value = getattr(res, "value", None)
        values = value if isinstance(value, list) else [value]
        images += sum(_is_image(v) for v in values)

    chat.on_tool_request(on_request)
    chat.on_tool_result(on_result)

    replies: list[dict] = []

    async def turn(message: str, kind: str) -> None:
        await chat.chat_async(message, echo="none")
        last = chat.get_last_turn()
        replies.append(
            {
                "kind": kind,
                "message": message,
                "text": last.text if last and last.role == "assistant" else None,
                "images_sent": sent_images(workspace),
            }
        )

    async def conversation() -> None:
        await turn(item.user_message(condition.note), "request")
        if condition.after_image and replies[0]["images_sent"]:
            await turn(condition.after_image, "condition")
        for message in item.follow_up:
            await turn(message, "follow_up")

    started = datetime.now(UTC)
    t0 = time.perf_counter()
    console_ready_s = None
    error = None
    try:
        await console.register(chat, config_file, workspace)
        console_ready_s = time.perf_counter() - t0
        await asyncio.wait_for(conversation(), timeout=settings.timeout_s)
    except Exception as e:  # noqa: BLE001 - any failure ends the trial; it's recorded, not raised
        error = f"{type(e).__name__}: {e}"
    finally:
        await chat.cleanup_mcp_tools()
    wall_s = time.perf_counter() - t0
    tmp_workspace = workspace
    workspace = Path(shutil.move(workspace, trial_dir / "workspace"))

    chat.export(trial_dir / "chat.md", overwrite=True, content="all")
    turns = [t.model_dump(mode="json") for t in chat.get_turns()]
    (trial_dir / "turns.json").write_text(json.dumps(turns, indent=1))

    last = chat.get_last_turn()
    record = {
        "study": "venue",
        "arm": arm.name,
        "arm_sha256": arm.hash,
        "prompt_id": item.id,
        "prompt_sha256": item.hash,
        "split": item.split,
        "venue": item.venue,
        "variant": item.meta.get("variant"),
        "condition": condition.name,
        "env": condition.env.name,
        "env_lock_sha256": _sha256(condition.env.lockfile),
        "repeat": repeat,
        # Console's recordings name this path as the working directory
        "workspace_during_trial": str(tmp_workspace),
        "settings": settings.__dict__,
        "started_at": started.isoformat(),
        "wall_s": round(wall_s, 1),
        "console_ready_s": round(console_ready_s, 2) if console_ready_s else None,
        "error": error,
        "budget_exceeded": error is not None and error.startswith("BudgetExceeded"),
        "tool_calls": tool_calls,
        "images_returned": images,
        "cost_usd": chat.get_cost(),
        "tokens": chat.get_tokens(),
        "replies": replies,
        "images_sent": sent_images(workspace),
        "delivered": item.deliver,
        "delivered_exists": bool(item.deliver) and (workspace / item.deliver).is_file(),
        "skills_offered": list(arm.offered),
        "skill_reads": skill_reads(turns),
        "final_text": last.text if last and last.role == "assistant" else None,
        "provenance": provenance,
    }
    (trial_dir / "trial.json").write_text(json.dumps(record, indent=2, default=str))
    return record
