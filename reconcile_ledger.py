"""Merge the published-jobs ledger with whatever landed on the branch meanwhile.

The scrape workflow commits published_jobs.json at the end of every run. If
anything else pushed to main while the run was publishing — another workflow, a
merged PR — the push is rejected and, before this existed, the ledger was simply
dropped. That is not a cosmetic loss: the ledger is the only record of what has
already been posted, so losing it makes the next run rediscover every one of
those roles as new.

The ledger is a set of apply URLs, so the two sides never really conflict: the
correct answer is the union. This script takes our copy, unions it with the copy
now on disk (theirs, after a reset onto the remote) and writes the result back.

    python reconcile_ledger.py <our-copy> [target]
"""

import json
import sys

# Matches save_seen() in collect_and_publish.py: the file is bounded so it cannot
# grow forever, keeping the newest entries, which are the ones dedupe needs.
MAX_ENTRIES = 20000


def _load(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return []
    return data if isinstance(data, list) else []


def reconcile(ours_path, target="published_jobs.json"):
    merged = sorted(set(_load(ours_path)) | set(_load(target)))[-MAX_ENTRIES:]
    with open(target, "w", encoding="utf-8") as f:
        json.dump(merged, f, indent=0)
    return merged


if __name__ == "__main__":
    ours = sys.argv[1]
    target = sys.argv[2] if len(sys.argv) > 2 else "published_jobs.json"
    result = reconcile(ours, target)
    print(f"Ledger reconciled: {len(result)} entries.")
