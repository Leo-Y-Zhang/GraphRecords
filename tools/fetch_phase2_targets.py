"""Snapshot the Phase 2 torus targets with their full published terms.

Kept separate from data/targets.json (the bishop family) so each phase has its
own offline snapshot and the test suites never touch the network.
"""
import json
import pathlib

from oeis_export import entry

OUT = pathlib.Path(__file__).resolve().parents[1] / "data" / "targets_phase2.json"

TARGETS = [
    "A298106",   # connected dominating sets, n X n torus
    "A295428",   # minimal dominating sets, n X n torus
    "A348000",   # minimal total dominating sets, n X n torus
    "A382530",   # minimum connected dominating sets, n X n torus
    "A303210",   # total dominating sets, n X n torus
    "A295429",   # connected minimal dominating sets, n X n torus
    "A347723",   # irredundant sets, n X n torus
    "A298124",   # connected induced subgraphs, n X n torus
]


def main():
    records = {}
    for aid in TARGETS:
        records[aid] = {k: v for k, v in entry(aid).items() if k != "author"}
        r = records[aid]
        print(f"{aid} off={r['offset']:5s} n={len(r['terms']):2d} {r['name'][:56]}")
        print(f"      {r['terms']}")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(records, indent=1, sort_keys=True), encoding="utf-8")
    print(f"\nwrote {OUT} with {len(records)} sequences")


if __name__ == "__main__":
    main()
