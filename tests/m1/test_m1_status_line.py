"""STEP 0 execution test: docs/m1/STATUS.md line 1 is one line of a known form, and the socket guard is on."""
import re
import socket
import unittest
from pathlib import Path

STATUS = Path(__file__).resolve().parents[2] / "docs" / "m1" / "STATUS.md"
LINE1 = re.compile(r"^(STEP [0-8]: \S.*|(BLOCKED|DELIVERED|FAILED)( [0-9]{3}[a-z])?: \S.*)$")   # a revision says which
#                                                                         (the owner's 186b form: "DELIVERED 186b: ...")


class StatusLineOne(unittest.TestCase):
    def test_line_one_is_one_known_state(self):
        first = STATUS.read_text(encoding="utf-8").split("\n", 1)[0]
        self.assertRegex(first, LINE1)

    def test_a_malformed_line_is_refused(self):
        for bad in ("", "step 0: lower case", "STEP 9: no such step", "DELIVERED:", "FAILED:", "Status: fine",
                    "STEP 0:", "DELIVERED 186b:", "DELIVERED 186B: x", "DELIVERED revised: x"):
            self.assertIsNone(LINE1.match(bad), bad)

    def test_a_revision_line_is_known(self):
        for good in ("DELIVERED 186b: a.mp4 and b.mp4, 55.5 s", "FAILED 186b: G17_onset_tail: hook 6.9 dB (max 1.0)",
                     "DELIVERED: a.mp4"):
            self.assertRegex(good, LINE1)

    def test_the_network_is_blocked(self):
        with self.assertRaises(OSError) as e:
            socket.create_connection(("example.com", 443), timeout=1)
        self.assertIn("network blocked", str(e.exception))


if __name__ == "__main__":
    unittest.main()
