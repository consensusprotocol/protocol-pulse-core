"""STEP 0 execution test: docs/pathc/STATUS.md line 1 is one line of a known form."""
import re
import unittest
from pathlib import Path

STATUS = Path(__file__).resolve().parents[2] / "docs" / "pathc" / "STATUS.md"
LINE1 = re.compile(r"^(STEP [0-9]: \S.*|BLOCKED: \S.*|DONE: \S.*|DELIVERED: \S.*|FAILED: \S.*|"
                   r"READY FOR \d+: \S.*)$")   # STEP 8 / 9


class StatusLineOne(unittest.TestCase):
    def test_line_one_is_one_known_state(self):
        first = STATUS.read_text(encoding="utf-8").split("\n", 1)[0]
        self.assertRegex(first, LINE1)

    def test_a_malformed_line_is_refused(self):
        for bad in ("", "step 0: lower case", "STEP 10: no such step", "DELIVERED:", "READY FOR: 175", "Status: fine", "STEP 0:"):
            self.assertIsNone(LINE1.match(bad), bad)


if __name__ == "__main__":
    unittest.main()
