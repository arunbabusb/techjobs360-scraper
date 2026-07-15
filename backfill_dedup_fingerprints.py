#!/usr/bin/env python3
"""One-shot backfill: add a content `fingerprint` to every entry in
posted_jobs.json so cross-run dedup catches historical duplicates on the
next scrape.

Runs entirely offline against the local file — no WP or API calls. Preserves
every existing field (including the legacy per-source `hash`), only *adds*
the `fingerprint` key. Idempotent: entries that already have a fingerprint
are left untouched unless `--recompute` is passed.

Usage:
    python backfill_dedup_fingerprints.py                # dry-run stats
    python backfill_dedup_fingerprints.py --write        # write in place
    python backfill_dedup_fingerprints.py --write --recompute
"""
import argparse
import json
import shutil
import sys
from collections import Counter
from pathlib import Path

from job_scraper import job_fingerprint

DEDUP_PATH = Path(__file__).parent / "posted_jobs.json"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--write", action="store_true", help="Write changes back to posted_jobs.json (default: dry-run)")
    ap.add_argument("--recompute", action="store_true", help="Recompute fingerprints even if already present")
    ap.add_argument("--path", default=str(DEDUP_PATH), help="Path to posted_jobs.json")
    args = ap.parse_args()

    path = Path(args.path)
    if not path.exists():
        print(f"ERROR: {path} does not exist", file=sys.stderr)
        return 2

    with path.open("r", encoding="utf-8") as fh:
        data = json.load(fh)

    if not isinstance(data, list):
        print(f"ERROR: expected JSON list, got {type(data).__name__}", file=sys.stderr)
        return 2

    stats = Counter()
    fingerprints = set()
    for item in data:
        stats["total"] += 1
        if isinstance(item, str):
            # legacy string-only entry (bare hash) — nothing to fingerprint
            stats["legacy_string_no_fp"] += 1
            continue
        if not isinstance(item, dict):
            stats["unknown_shape"] += 1
            continue

        existing = item.get("fingerprint")
        if existing and not args.recompute:
            stats["already_has_fp"] += 1
            fingerprints.add(existing)
            continue

        title = item.get("title") or ""
        company = item.get("company") or ""
        location = item.get("location") or ""
        if not (title or company):
            stats["no_title_or_company"] += 1
            continue

        fp = job_fingerprint(title, company, location)
        if not fp:
            stats["fingerprint_empty"] += 1
            continue

        item["fingerprint"] = fp
        stats["fingerprint_added"] += 1
        fingerprints.add(fp)

    stats["unique_fingerprints"] = len(fingerprints)
    # Duplicates in the historical file are informational — we don't remove
    # them (that would rewrite history), but they show how many posts on the
    # site already share a fingerprint (i.e. the vendor's #1 complaint made
    # visible with the new key).
    fp_counter = Counter()
    for item in data:
        if isinstance(item, dict) and item.get("fingerprint"):
            fp_counter[item["fingerprint"]] += 1
    dupe_groups = [(fp, n) for fp, n in fp_counter.items() if n > 1]
    stats["entries_in_dupe_groups"] = sum(n for _, n in dupe_groups)
    stats["duplicate_groups"] = len(dupe_groups)

    print("Backfill stats:")
    for k, v in sorted(stats.items()):
        print(f"  {k:>28}: {v}")

    if dupe_groups:
        print("\nTop 10 duplicate groups (fingerprint, count) — historical, not removed:")
        for fp, n in sorted(dupe_groups, key=lambda x: -x[1])[:10]:
            example = next(
                (it for it in data if isinstance(it, dict) and it.get("fingerprint") == fp),
                None,
            )
            label = ""
            if example:
                label = f"  [{example.get('title')!r} @ {example.get('company')!r}]"
            print(f"  {fp[:12]}  x{n}{label}")

    if not args.write:
        print("\nDry-run only. Re-run with --write to save changes.")
        return 0

    backup = path.with_suffix(path.suffix + ".bak")
    shutil.copy2(path, backup)
    print(f"\nBackup written: {backup}")
    with path.open("w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2, ensure_ascii=False)
    print(f"Rewrote {path} with fingerprints.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
