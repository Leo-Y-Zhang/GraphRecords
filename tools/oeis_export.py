"""One OEIS entry from the export that the OEIS publishes itself.

github.com/oeis/oeisdata holds every entry in the OEIS internal format, at most about
a day old (CC BY-SA 4.0, https://oeis.org). oeis.org closes its search to programs in
robots.txt, so nothing here asks it: new sequences are looked for by hand, and the
tools refresh the ones that a snapshot already names.
"""
import re
import time
import urllib.request

URL = "https://raw.githubusercontent.com/oeis/oeisdata/main/seq/{}/{}.seq"
UA = {"User-Agent": "graph-records-snapshot/1.0"}
FIELDS = {"N": "name", "O": "offset", "K": "keyword", "A": "author"}


def parse(aid, text):
    """{name, offset, keyword, author, terms}. Anything but the entry asked for is an error."""
    lines = re.findall(rf"^%([A-Z]) {aid} ?(.*)$", text, re.M)
    record = {
        name: "".join(body for key, body in lines if key == field)
        for field, name in FIELDS.items()
    }
    data = ",".join(body for wanted in "STU" for key, body in lines if key == wanted)
    record["terms"] = [int(x) for x in data.split(",") if x.strip()]
    if not record["terms"] or not record["offset"]:
        raise ValueError(f"{aid}: not an OEIS entry")
    return record


def entry(aid, attempts=3):
    """Reads one entry. It raises when it cannot: a snapshot without it would look complete."""
    for left in reversed(range(attempts)):
        try:
            with urllib.request.urlopen(
                urllib.request.Request(URL.format(aid[:4], aid), headers=UA), timeout=60
            ) as r:
                return parse(aid, r.read().decode("utf-8", "replace"))
        except OSError:
            if not left:
                raise
            time.sleep(5)
