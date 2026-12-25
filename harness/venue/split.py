"""The venue corpus's dev/test split (VENUE_EVALS_PLAN.md §3.3): 20 dev / 10 test, stratified
by venue (4 dev and 2 test of each venue's 6 items), from a seed Rich chooses.

    uv run harness/venue/split.py --seed N             # show the split it would make
    uv run harness/venue/split.py --seed N --apply     # move the items, write split.json

Takes every item in corpus-venues/unsplit/. Dev items move to corpus-venues/dev/, test items
to corpus-venues/test/, which was gitignored until the final run (D5). corpus-venues/split.json
records the seed, each dev item's hash, and the test items' hashes with no ids, so the split
can be checked once the test items are published without their being readable before then.
An item's hash covers its id and its prompt.json, truth.py and checks.py.
"""

import argparse
import datetime as dt
import hashlib
import json
import random
import shutil
import sys
from collections import defaultdict
from pathlib import Path

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from harness import REPO
from harness.venue import corpus

RECORD = corpus.CORPUS / "split.json"
TEST_SHARE = 1 / 3


def item_hash(item: corpus.Item) -> str:
    h = hashlib.sha256(item.id.encode())
    for name in ("prompt.json", "truth.py", "checks.py"):
        path = item.dir / name
        h.update(name.encode())
        h.update(path.read_bytes() if path.is_file() else b"")
    return h.hexdigest()


def assign(items: list[corpus.Item], seed: int) -> dict[str, str]:
    """Item id -> "dev" or "test": a third of each venue's items, rounded, go to test."""
    rng = random.Random(seed)
    by_venue: dict[str, list[corpus.Item]] = defaultdict(list)
    for item in items:
        by_venue[item.venue].append(item)
    out = {}
    for venue in sorted(by_venue):
        group = sorted(by_venue[venue], key=lambda i: i.id)
        rng.shuffle(group)
        n_test = round(len(group) * TEST_SHARE)
        for n, item in enumerate(group):
            out[item.id] = "test" if n < n_test else "dev"
    return out


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--apply", action="store_true", help="move the items")
    args = parser.parse_args()
    if RECORD.exists():
        raise SystemExit(f"{RECORD.relative_to(REPO)} exists: the corpus is already split")
    if corpus.ids("dev") or corpus.ids("test"):
        raise SystemExit("corpus-venues/dev/ or test/ already has items")

    items = [corpus.load(i) for i in corpus.ids("unsplit")]
    if not items:
        raise SystemExit("corpus-venues/unsplit/ has no items")
    split = assign(items, args.seed)

    counts = defaultdict(lambda: {"dev": 0, "test": 0})
    for item in items:
        counts[item.venue][split[item.id]] += 1
    for venue in corpus.VENUES:
        print(f"{venue:<11} dev {counts[venue]['dev']:>2}  test {counts[venue]['test']:>2}")
    n_test = sum(s == "test" for s in split.values())
    print(f"{'total':<11} dev {len(split) - n_test:>2}  test {n_test:>2}")
    if not args.apply:
        print("\n(dry run: pass --apply to move the items; test ids aren't printed)")
        return

    hashes = {i.id: item_hash(i) for i in items}
    record = {
        "seed": args.seed,
        "date": dt.date.today().isoformat(),
        "dev": {i: hashes[i] for i in sorted(hashes) if split[i] == "dev"},
        "test": sorted(hashes[i] for i in hashes if split[i] == "test"),
    }
    for item in items:
        dest = corpus.CORPUS / split[item.id] / item.id
        dest.parent.mkdir(exist_ok=True)
        shutil.move(item.dir, dest)
    unsplit = corpus.CORPUS / "unsplit"
    if not any(unsplit.iterdir()):
        unsplit.rmdir()
    RECORD.write_text(json.dumps(record, indent=2) + "\n")
    print(f"\nmoved; wrote {RECORD.relative_to(REPO)}")


if __name__ == "__main__":
    main()
