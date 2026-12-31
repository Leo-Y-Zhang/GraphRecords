"""The snapshot tools read the OEIS's own export.

A page that is not the entry must not become an empty entry.
"""
import pathlib
import re
import sys

import pytest

TOOLS = pathlib.Path(__file__).resolve().parents[1] / "tools"
sys.path.insert(0, str(TOOLS))
import oeis_export  # noqa: E402

ENTRY = """%I A290719 #17 Aug 13 2026 12:18:40
%S A290719 1,3,22,168,
%T A290719 5251,194751
%N A290719 Number of (non-null) connected induced subgraphs in the n X n black bishop graph.
%K A290719 nonn,more
%O A290719 1,2
%A A290719 _Eric W. Weisstein_, Aug 09 2017
%E A290719 a(8)-a(9) from _Andrew Howroyd_, Aug 15 2017
"""


def test_an_entry_is_read_over_all_its_data_lines():
    assert oeis_export.parse("A290719", ENTRY) == {
        "name": "Number of (non-null) connected induced subgraphs in the n X n black bishop graph.",
        "offset": "1,2",
        "keyword": "nonn,more",
        "author": "_Eric W. Weisstein_, Aug 09 2017",
        "terms": [1, 3, 22, 168, 5251, 194751],
    }


@pytest.mark.parametrize(
    "aid,text", [("A290719", "404: Not Found"), ("A290769", ENTRY), ("A290719", "<html>")]
)
def test_anything_else_is_an_error(aid, text):
    with pytest.raises(ValueError):
        oeis_export.parse(aid, text)


def test_no_tool_asks_the_search_that_oeis_org_closes_to_programs():
    for tool in TOOLS.glob("*.py"):
        source = tool.read_text(encoding="utf-8")
        assert not re.search(r"oeis\.org/(search|draft|history|edit)", source), tool.name


def test_every_program_that_reads_from_oeis_org_waits_between_two_requests():
    asking = [path for folder in (TOOLS, TOOLS.parent / "standalone")
              for path in folder.glob("*.py")
              if re.search(r"Request\(\s*f?\"https://oeis\.org", path.read_text(encoding="utf-8"))]
    assert len(asking) == 3
    for path in asking:
        assert "time.sleep(10)" in path.read_text(encoding="utf-8"), path.name
