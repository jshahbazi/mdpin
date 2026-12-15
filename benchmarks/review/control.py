"""Sensitivity check planned after the first simple handoff. See protocol.md."""
import sys

from cases import FIELDS, fixture
import run


def unique_fixture(index, level):
    case = fixture(index, level)
    rows = case["initial"].split("\n")
    alternatives = ["10 25 4 200 100 18 1 yaml auditor 2".split(),
                    "45 15 7 50 30 72 5 tsv lead 6".split()]
    first = case["keys"][0]["scope"]
    for key in case["keys"]:
        j = FIELDS.index(key["field"])
        ledger = case["reference"].splitlines()[1+j].split(" | ")
        before = next(v for v in ledger[1:] if v in key["old"] and v not in key["good"])
        replacement = alternatives[int(key["scope"] != first)][j]
        key["old"] = key["old"].replace(before, replacement)
        rows[key["line"]-1] = key["old"]
    case["initial"] = "\n".join(rows)
    for key in case["keys"]:
        assert key["old"] != key["good"] and rows.count(key["old"]) == 1, key
    return case


if __name__ == "__main__":
    if "--prompt-only" in sys.argv:
        sys.argv.remove("--prompt-only")
        run.ORDER = ["simple0", "simple2"]
    else:
        run.fixture = unique_fixture
        run.ORDER = ["complex1", "simple0", "simple2", "complex0"]
    run.COMMON = run.COMMON.replace("Work only in this directory, on guide.md and the specified handoff.",
                                   "Read guide.md in this directory. All instructions are in this message.")
    run.main()
