from copy import deepcopy
import unittest

from experiments.bench20 import split
from experiments.bench20.pilot import cases
from veritas.studio import Invalid, tables


def fixture():
    # Test data have no relationship to any sequestered observation.
    return tables.task([tables.row("Q", "test", "1", "u", "A"), tables.row("Z", "test", "2", "u", "B")],
                       op="count", selector="group", match="B")


class Partitions(unittest.TestCase):
    def test_pilot(self):
        b = split.Boundary()
        for item in cases():
            b.add("development", split.require_development(item), item["task"])
        with self.assertRaises(Invalid):
            b.reserve("reserved", "other", ["mean.id"])

    def test_skip_a_known_or_reordered_reader(self):
        b = split.Boundary()
        c = cases()[9]["task"]
        b.add("development", split.MUNICIPAL, c)
        order = deepcopy(c)
        order["id"] = "unrelated"
        order["rows"].reverse()
        order["allow"].reverse()
        with self.assertRaises(Invalid):
            b.add("development", split.MUNICIPAL, order)

    def test_no_shared_series_or_group(self):
        b = split.Boundary()
        for source, family in ((split.MUNICIPAL, "count.group"), ("another", "lookup.label"),
                               ("another", "not.a.family"), (split.INVOICES, "invoice")):
            with self.assertRaises(Invalid):
                b.reserve("outside", source, [family])
        b.reserve("outside", "another", ["count.group"])
        with self.assertRaises(Invalid):
            b.reserve("third", "third", ["count.group"])
        with self.assertRaises(Invalid):
            b.add("development", split.MUNICIPAL, fixture())
        parent = b.add("outside", "another", fixture())
        child = fixture()
        child["rows"][0]["value"] = "5"
        b.add("outside", "another", child, parent_sha256=parent)
        with self.assertRaises(Invalid):
            b.add("development", split.MUNICIPAL, cases()[0]["task"], parent_sha256=parent)
        with self.assertRaises(Invalid):
            b.add("outside", "another", cases()[1]["task"])
        with self.assertRaises(Invalid):
            b.add("outside", split.MUNICIPAL, child)


if __name__ == "__main__":
    unittest.main()
