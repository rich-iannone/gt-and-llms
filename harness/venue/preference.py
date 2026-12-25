"""The preference study's requests (VENUE_EVALS_PLAN.md §4.1): corpus-preference/items/<id>/
with prompt.json and data.csv. items/ was gitignored until the study was done; hashes.json,
committed before the stimuli were made, has each item's hash (D5).

prompt.json has `id`, `stratum` (small, medium or large), `prompt`, `source` and `extract`
(the Polars code that made data.csv from data/). data.csv is pasted into the request, so the
model sees the data and not a file (a §4.1 clarification, 2026-12-24).

    uv run harness/venue/preference.py check     # the strata's sizes, and the hashes
    uv run harness/venue/preference.py hashes    # write corpus-preference/hashes.json
"""

import argparse
import csv
import hashlib
import io
import json
import sys
from dataclasses import dataclass
from pathlib import Path

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from harness import REPO

CORPUS = REPO / "corpus-preference"
ITEMS = CORPUS / "items"
HASHES = CORPUS / "hashes.json"
STRATA = ("small", "medium", "large")
PER_STRATUM = 16


@dataclass(frozen=True)
class Item:
    id: str
    stratum: str
    prompt: str
    csv: str
    dir: Path

    @property
    def shape(self) -> tuple[int, int]:
        """Rows (not counting the header) and columns."""
        rows = list(csv.reader(io.StringIO(self.csv)))
        return len(rows) - 1, len(rows[0])

    def message(self) -> str:
        """The request as both conditions send it: the question, then the data."""
        return f"{self.prompt}\n\n```csv\n{self.csv.rstrip()}\n```"

    @property
    def hash(self) -> str:
        return hashlib.sha256(self.message().encode()).hexdigest()


def load(item_id: str) -> Item:
    path = ITEMS / item_id / "prompt.json"
    if not path.is_file():
        raise SystemExit(f"no preference item named {item_id!r} under {ITEMS}")
    spec = json.loads(path.read_text())
    if spec["id"] != item_id:
        raise SystemExit(f"{path} has id {spec['id']!r}")
    if spec["stratum"] not in STRATA:
        raise SystemExit(f"{item_id}: stratum {spec['stratum']!r} isn't one of {STRATA}")
    return Item(
        id=item_id,
        stratum=spec["stratum"],
        prompt=spec["prompt"],
        csv=(path.parent / "data.csv").read_text(),
        dir=path.parent,
    )


def load_all() -> list[Item]:
    return [load(p.parent.name) for p in sorted(ITEMS.glob("*/prompt.json"))]


def problems(items: list[Item]) -> list[str]:
    """Where the items break §4.1's strata: 16 in each, small ≤ 5 rows and ≤ 4 columns, large
    20–50 rows (medium sits between). Whether a medium item has structure is read by people."""
    out = []
    for s in STRATA:
        if (n := sum(i.stratum == s for i in items)) != PER_STRATUM:
            out.append(f"{s}: {n} items, not {PER_STRATUM}")
    for i in items:
        rows, cols = i.shape
        if i.stratum == "small" and (rows > 5 or cols > 4):
            out.append(f"{i.id}: {rows} x {cols}, too big for small")
        if i.stratum == "medium" and rows >= 20:
            out.append(f"{i.id}: {rows} rows, large rather than medium")
        if i.stratum == "large" and not 20 <= rows <= 50:
            out.append(f"{i.id}: {rows} rows, not 20-50")
    if HASHES.is_file():
        committed = json.loads(HASHES.read_text())["items"]
        now = {i.id: i.hash for i in items}
        for item_id in sorted(set(committed) | set(now)):
            if committed.get(item_id) != now.get(item_id):
                out.append(f"{item_id}: doesn't match hashes.json")
    return out


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawTextHelpFormatter
    )
    parser.add_argument("command", choices=("check", "hashes"))
    args = parser.parse_args()
    items = load_all()
    if args.command == "hashes":
        # no strata here: they're blinded until the ratings are done (§4.2)
        HASHES.write_text(json.dumps({"items": {i.id: i.hash for i in items}}, indent=2) + "\n")
        print(f"wrote {HASHES.relative_to(REPO)} ({len(items)} items)")
    found = problems(items)
    for p in found:
        print(p)
    if args.command == "check":
        print(f"{len(items)} items, {len(found)} problems")
    sys.exit(1 if found else 0)


if __name__ == "__main__":
    main()
