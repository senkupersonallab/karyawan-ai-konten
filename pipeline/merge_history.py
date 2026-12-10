"""Merge the history entries from one copy of history.json into another (by id; newer status wins)."""
import json
import sys


def main(src, dst):
    mine = json.load(open(src, encoding="utf-8"))
    try:
        base = json.load(open(dst, encoding="utf-8"))
    except FileNotFoundError:
        base = []
    idx = {h.get("id"): i for i, h in enumerate(base)}
    for h in mine:
        if h.get("id") in idx:
            if h.get("status") != "menunggu":  # keep a decided status from either side
                base[idx[h["id"]]] = h
        else:
            base.append(h)
    with open(dst, "w", encoding="utf-8") as f:
        json.dump(base, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
