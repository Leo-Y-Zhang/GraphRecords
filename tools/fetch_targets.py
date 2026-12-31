"""Refresh data/targets.json, the snapshot of every bishop-graph sequence, from the OEIS's export.

The snapshot is committed and the tests read it offline, so the suite never depends on
the network. The sequences are those it already names. They were found in July 2026 with
a search for "bishop graph"; a new one is looked for by hand and its number added.
"""
import json
import pathlib

from oeis_export import entry

OUT = pathlib.Path(__file__).resolve().parents[1] / "data" / "targets.json"


def main():
    records = {aid: entry(aid) for aid in sorted(json.loads(OUT.read_text(encoding="utf-8")))}
    OUT.write_text(json.dumps(records, indent=1, sort_keys=True), encoding="utf-8")
    print(f"wrote {OUT} with {len(records)} sequences")


if __name__ == "__main__":
    main()
