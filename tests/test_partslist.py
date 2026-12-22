"""python -m unittest discover -s tests   (from the project folder)"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from designators import designator_share, expand_designators  # noqa: E402
from partslist import after_colon, heading_role, parse_cf_block  # noqa: E402


def cf_block(columns):
    """What CF puts on the clipboard: one column per text entity."""
    rows = max(len(c) for c in columns)
    return "\r\n".join("\t".join(c[r] if r < len(c) else "" for c in columns)
                       for r in range(rows)) + "\r\n"


ITEM = ["1", "2", "3", "4", "5"]
QTY = ["2", "4", "1", "1", "2"]
PN = ["13002-20009", "13002-20019", "13003-20007", "PCDG36ADR-01", "19001-00001"]
DESC = ["CAP-TANT-SM: 1.0uF,25V", "CAP-TANT-SM: 1.0uF,10V,0805",
        "IC-PWR SUPERV-SM:STM6322,2.9V,SOT23-5", "PCB: 2 CHANNEL", "RES-SM: 10K,0402"]
MANUF = ["NICHICON: F931E105MAA", "AVX: TAJR105K010RNJ", "ST: STM6322RWB6F",
         "PCDG36ADR-01", "Murata Electronics: GRM21BR60J107ME15L"]
USAGE = ["C4,C49.", "C6,C7,C53,C54.", "U3.", "SEE VIEW.", "SIDE OF C9,C96."]


class CfBlock(unittest.TestCase):
    def test_headings_interleaved_like_cf(self):
        # CF orders by X: a heading can land either side of its column.
        cols = [["ITEM"], ITEM, ["QTY"], QTY, ["US PART NUMBER"], PN,
                DESC, ["DESCRIPTION"], ["PARTS LIST"], MANUF,
                ["TYPICAL MANUF & P/N"], USAGE, ["USAGE"]]
        pl = parse_cf_block(cf_block(cols))
        self.assertEqual(pl.warnings, [])
        self.assertEqual(len(pl.rows), 5)
        r = pl.rows[1]
        self.assertEqual((r.item, r.qty, r.pn), ("2", "4", "13002-20019"))
        self.assertEqual(r.desc, DESC[1])
        self.assertEqual(r.manuf, MANUF[1])
        self.assertEqual(r.usage, USAGE[1])

    def test_no_headings(self):
        pl = parse_cf_block(cf_block([ITEM, QTY, PN, DESC, MANUF, USAGE]))
        self.assertEqual([r.qty for r in pl.rows], QTY)
        self.assertEqual([r.item for r in pl.rows], ITEM)
        self.assertEqual([r.manuf for r in pl.rows], MANUF)

    def test_blank_last_usage_keeps_rows(self):
        # CF drops trailing blank lines, so USAGE comes up one short.
        usage = USAGE[:4]
        pl = parse_cf_block(cf_block([QTY, DESC, MANUF, usage]))
        self.assertEqual(len(pl.rows), 5)
        self.assertEqual(pl.rows[4].usage, "")
        self.assertEqual(pl.rows[4].desc, DESC[4])

    def test_two_blocks_join(self):
        cols = [QTY[:3], DESC[:3], USAGE[:3], QTY[3:], DESC[3:], USAGE[3:]]
        pl = parse_cf_block(cf_block(cols))
        self.assertEqual([r.desc for r in pl.rows], DESC)
        self.assertEqual([r.usage for r in pl.rows], USAGE)

    def test_headings(self):
        self.assertEqual(heading_role("TYPICAL MANUF & P/N"), "manuf")
        self.assertEqual(heading_role("US PART NUMBER"), "pn")
        self.assertIsNone(heading_role("PARTS LIST"))


class Usage(unittest.TestCase):
    def test_words_around_a_designator(self):
        self.assertEqual(expand_designators("SIDE OF C9,C96."), ["C9", "C96"])

    def test_ranges_and_notes(self):
        self.assertEqual(len(expand_designators(
            "C9,C46,C47,C57,C58,C64-C76,C96-C100.")), 23)
        self.assertEqual(expand_designators("SEE VIEW."), [])

    def test_description_is_not_usage(self):
        self.assertLess(designator_share("IC-PWR SUPERV-SM:STM6322,2.9V,SOT23-5"), 0.5)
        self.assertEqual(designator_share("C6,C7,C53,C54."), 1.0)

    def test_after_colon(self):
        self.assertEqual(after_colon("Murata Electronics: GRM21BR60J107ME15L"),
                         "GRM21BR60J107ME15L")
        self.assertEqual(after_colon("TDK : CGA3E2X7R1H103K080AA"), "CGA3E2X7R1H103K080AA")
        self.assertEqual(after_colon("PCDG36ADR-01"), "PCDG36ADR-01")


if __name__ == "__main__":
    unittest.main()
