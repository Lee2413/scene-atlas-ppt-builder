#!/usr/bin/env python3
"""Validate that subgroups.json and scenes_classified.json are consistent.

Usage:
    python3 -m scripts.validate scenes_classified.json subgroups.json
"""
import json
import sys
from collections import Counter


def main(classified_path: str, subgroups_path: str) -> int:
    cls = json.load(open(classified_path, encoding="utf-8"))
    sub = json.load(open(subgroups_path, encoding="utf-8"))

    total_cls = len(cls)
    total_sub = sum(len(v) for bg in sub.values() for v in bg.values())
    print(f"classified: {total_cls}, subgroups: {total_sub}")

    # Bucket-level count check
    by_bucket = Counter(c["bucket"] for c in cls)
    for b in sub:
        sub_count = sum(len(v) for v in sub[b].values())
        if by_bucket.get(b, 0) != sub_count:
            print(f"!! bucket {b}: classified={by_bucket[b]} subgroups={sub_count}")

    # Short name coverage
    cls_names = set(c["short_name"] for c in cls)
    sub_names = set(n for bg in sub.values() for v in bg.values() for n in v)
    missing_in_sub = cls_names - sub_names
    missing_in_cls = sub_names - cls_names
    if missing_in_sub:
        print(f"!! In classified but not in subgroups: {sorted(missing_in_sub)}")
    if missing_in_cls:
        print(f"!! In subgroups but not in classified: {sorted(missing_in_cls)}")

    ok = (total_cls == total_sub) and not missing_in_sub and not missing_in_cls
    print("OK" if ok else "FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)
    sys.exit(main(sys.argv[1], sys.argv[2]))
