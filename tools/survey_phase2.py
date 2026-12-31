"""Reconnaissance for Phase 2: the local board-graph families.

Phase 1 established a sharp rule -- predicates needing only class occupancy
collapse, predicates needing populations do not. That rule was derived on rook
graphs. Phase 2 targets graphs where adjacency is LOCAL under a row-major sweep
(grid, king, knight, triangular grid, torus), where the standard attack is a
broken-profile DP instead.

This script answers the only question that decides whether Phase 2 is worth
planning: how many terms do those entries actually have, and which predicates do
they use? It refreshes data/phase2_survey.json, whose sequences were found in July 2026 by
searching the OEIS for each family with keyword:more.
"""
import json
import pathlib
import re
from collections import defaultdict

from oeis_export import entry

OUT = pathlib.Path(__file__).resolve().parents[1] / "data" / "phase2_survey.json"


def main():
    records = json.loads(OUT.read_text(encoding="utf-8"))
    for aid, record in records.items():
        now = entry(aid)
        record.update({k: now[k] for k in ("name", "offset", "keyword")}, nterms=len(now["terms"]))
    OUT.write_text(json.dumps(records, indent=1, sort_keys=True), encoding="utf-8")

    # group by predicate so the cheap ones are visible
    groups = defaultdict(list)
    for aid, r in records.items():
        m = re.match(r"Number of (.+?) (?:in|on|of) ", r["name"])
        key = (m.group(1) if m else r["name"][:44]).lower()
        key = re.sub(r"\(.*?\)", "", key).strip()
        groups[key].append((aid, r["nterms"]))

    print(f"\n{len(records)} sequences with keyword:more across the local families\n")
    print(f"{'predicate':44s} {'seqs':>4s} {'fewest terms':>12s}")
    # biggest predicate groups first, and within a size the ones whose shortest
    # entry is shortest -- those are the most extendable targets.
    def _rank(kv):
        return -len(kv[1]), min(x[1] for x in kv[1])

    for key, v in sorted(groups.items(), key=_rank)[:24]:
        print(f"{key[:44]:44s} {len(v):>4d} {min(x[1] for x in v):>12d}")
    print(f"\nwrote {OUT}")


if __name__ == "__main__":
    main()
