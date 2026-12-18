"""Venue corpus items: corpus-venues/<split>/<id>/ with prompt.json, truth.py and checks.py
(VENUE_EVALS_PLAN.md §3.3). <split> is dev, test, unsplit, or examples (the hand-made items
the harness is checked on, which are never in a run's dev or test set).

prompt.json has `id`, `venue`, `prompt`, `data`, and optionally `follow_up` (turns sent, in
order, after each reply), `variant` ("fix_paste"), `deliver` (the file name, for the Word and
email venues), `size` and `source`.
"""

import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path

from harness import REPO
from harness.corpus import DATA

CORPUS = REPO / "corpus-venues"
VENUES = ("terminal", "chat_text", "chat_image", "word", "email")
DELIVER = {"word": "report.docx", "email": "table.html"}


@dataclass(frozen=True)
class Item:
    id: str
    split: str
    venue: str
    prompt: str
    data: list[str]
    dir: Path
    follow_up: list[str] = field(default_factory=list)
    meta: dict = field(default_factory=dict)

    @property
    def deliver(self) -> str | None:
        """The file the person gets, for the venues that deliver one."""
        return self.meta.get("deliver") or DELIVER.get(self.venue)

    @property
    def hash(self) -> str:
        """Hash of what the model sees: the request, the follow-up turns and the data files."""
        h = hashlib.sha256(self.prompt.encode())
        for turn in self.follow_up:
            h.update(turn.encode())
        for name in sorted(self.data):
            h.update(name.encode())
            h.update((DATA / name).read_bytes())
        return h.hexdigest()

    def user_message(self, note: str | None = None) -> str:
        files = ", ".join(f"`data/{name}`" for name in self.data)
        label = "Data file" if len(self.data) == 1 else "Data files"
        prompt = f"{self.prompt}\n\n{note}" if note else self.prompt
        return f"{label}: {files}.\n\n{prompt}" if self.data else prompt


def load(item_id: str) -> Item:
    matches = list(CORPUS.glob(f"*/{item_id}/prompt.json"))
    if not matches:
        raise SystemExit(f"no venue item named {item_id!r} under {CORPUS}")
    if len(matches) > 1:
        raise SystemExit(f"{item_id!r} is in more than one split: {matches}")
    path = matches[0]
    spec = json.loads(path.read_text())
    if spec["id"] != item_id:
        raise SystemExit(f"{path} has id {spec['id']!r}")
    if spec["venue"] not in VENUES:
        raise SystemExit(f"{item_id}: venue {spec['venue']!r} isn't one of {', '.join(VENUES)}")
    for name in spec["data"]:
        if not (DATA / name).is_file():
            raise SystemExit(f"{item_id}: data file {name} isn't in data/")
    known = ("id", "venue", "prompt", "data", "follow_up")
    return Item(
        id=item_id,
        split=path.parent.parent.name,
        venue=spec["venue"],
        prompt=spec["prompt"],
        data=spec["data"],
        dir=path.parent,
        follow_up=spec.get("follow_up", []),
        meta={k: v for k, v in spec.items() if k not in known},
    )


def ids(split: str | None = None) -> list[str]:
    pattern = f"{split or '*'}/*/prompt.json"
    return sorted(p.parent.name for p in CORPUS.glob(pattern))
