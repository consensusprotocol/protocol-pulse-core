"""The editor's call under the spend day's one ledger (the execution owner, 9 Dec 2026 20:40 ET, item 2 option (b)).

Build 197 (8 Dec, 23:56 ET): the day's ledger had $2.657 spent of the $5.00 ceiling; the editor's 24 h call
(gpt-6.1-sol, a 46,691-character prompt) was refused BEFORE it was sent, because the router reserves a call's upper
bound first and at max_tokens 16000 that bound was $2.70 against $2.343 of room. The owner set the editor's cap to
6000 output tokens (its recorded answers, reasoning included, used 1,244-2,347). Held here with the REAL router and
the REAL spend ceiling on a temporary ledger at build 197's figures, only the vendor's transport stubbed (no socket):
the same call is now reserved within the room and sent, and the cap it is sent with is at least twice the largest
answer on record; with the old cap the same call is refused before any request, exactly as build 197 was."""
import json
import os
import shutil
import tempfile
import unittest
from datetime import datetime, timezone
from unittest import mock

from m1 import launch as ML  # noqa: F401  (first: it puts tests/package and its lean/ folder on the path)
from m1 import editor as ED
import proof_ledger as PLD  # noqa: E402
import providers as P  # noqa: E402
import spend_ceiling as SC  # noqa: E402

from test_m1_editor import GOOD, enumeration  # noqa: E402  (this folder is on the path: no packages here)

NOW = datetime(2026, 12, 9, 4, 56, tzinfo=timezone.utc)      # build 197's editor call (23:56 ET 8 Dec)
SPENT_197 = 2.657                                             # the day's figure on the ceiling's basis then
CEILING = 5.00                                                # the launch's --ceiling-usd
PROMPT_197 = 46691                                            # build 197's 24 h editor prompt, characters
MOST_OUT_ON_RECORD = 2347                                     # build 196's 72 h answer: the largest of 13
PROD_ENV = ("PP_SPEND_PROD_BUILDER", "PP_SPEND_PROD_OUTSIDE", "PP_SPEND_PROD_RUNS", "PP_SPEND_ONE_WAIT_S",
            SC.CAP_ENV)


class TheEditorsReservation(unittest.TestCase):
    def setUp(self):
        import socket
        saved = (socket.getaddrinfo, socket.create_connection, socket.socket.connect, socket.socket.connect_ex)

        def blocked(*a, **k):
            raise OSError("the network is blocked by this test")
        socket.getaddrinfo = socket.create_connection = blocked
        socket.socket.connect = socket.socket.connect_ex = blocked
        self.addCleanup(self._restore_socket, saved)
        self.tmp = tempfile.mkdtemp(prefix="m1_editor_reserve_")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        prod = os.path.join(self.tmp, "prod")                 # B1 (b): production's day ledgers: empty stand-ins
        os.makedirs(prod)
        env = {k: os.environ.get(k) for k in PROD_ENV}
        self.addCleanup(self._restore_env, env)
        os.environ.update(PP_SPEND_PROD_BUILDER=prod, PP_SPEND_PROD_OUTSIDE=os.path.join(prod, "outside.jsonl"),
                          PP_SPEND_PROD_RUNS="no-production-run-in-tests", PP_SPEND_ONE_WAIT_S="5",
                          **{SC.CAP_ENV: f"{CEILING:.2f}"})
        self.path = SC.ledger_path(NOW, os.path.join(self.tmp, "spend"))
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        SC.init_day({}, by="test", path=self.path, now=NOW)
        SC.seed({"builder:pp-m1": SPENT_197}, path=self.path, now=NOW)
        self.envfile = os.path.join(self.tmp, "env")
        with open(self.envfile, "w") as f:
            f.write("OPENAI_API_KEY=not-a-key\nGEMINI_API_KEY_MEDLEY=not-a-key\n")
        self.lj = os.path.join(self.tmp, "lineups.json")
        with open(self.lj, "w") as f:
            json.dump(enumeration(), f)
        self.out = os.path.join(self.tmp, "choices.json")
        self.sent = []

    @staticmethod
    def _restore_socket(saved):
        import socket
        socket.getaddrinfo, socket.create_connection, socket.socket.connect, socket.socket.connect_ex = saved

    @staticmethod
    def _restore_env(env):
        for k, v in env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v

    def transport(self, url, body, headers, timeout):
        """The vendor's side: what was sent, and what the ledger held while it was in flight."""
        held = sum(float(x) for x in SC.read(self.path)["reserved"].values())
        self.sent.append({"url": url, "body": body, "held": held})
        return {"choices": [{"message": {"content": json.dumps(GOOD)}}],
                "usage": {"prompt_tokens": 14000, "completion_tokens": 1800}}

    def run_editor(self):
        router = P.Router(env_path=self.envfile, spend_path=self.path, limit_usd=CEILING, limit_basis="reported",
                          uncapped=("heimdall",), chains={ED.ROLE: list(ED.EDITOR_CHAIN)}, ceiling=True)
        real = ED.prompt_of

        def prompt_of_197(*a, **k):                           # build 197's prompt size; labels and alternates as made
            prompt, labels, alts = real(*a, **k)
            return prompt + "\n" + "x" * max(0, PROMPT_197 - len(prompt) - 1), labels, alts
        with mock.patch.object(PLD, "build_router", lambda *a, **k: router), \
                mock.patch.object(ED, "prompt_of", prompt_of_197), \
                mock.patch.object(P, "_http_json", self.transport):
            rc = ED.main(["--lineups", self.lj, "--out", self.out])
        with open(self.out) as f:
            return rc, json.load(f)

    def test_build_197s_call_is_reserved_within_the_days_room_and_sent(self):
        rc, rec = self.run_editor()
        self.assertEqual(rc, 0, rec)
        self.assertEqual(rec["answered_by"], "openai:gpt-6.1-sol")
        self.assertEqual(len(self.sent), 1)
        sent = self.sent[0]
        self.assertTrue(sent["url"].startswith("https://api.openai.com/"))
        self.assertGreaterEqual(len(sent["body"]["messages"][1]["content"]), PROMPT_197)
        room = CEILING - SPENT_197
        self.assertGreater(sent["held"], 0.0)                 # the call was reserved before it was sent ...
        self.assertLessEqual(sent["held"], room)              # ... within the room build 197 had
        self.assertGreaterEqual(sent["body"]["max_completion_tokens"], 2 * MOST_OUT_ON_RECORD)
        d = SC.read(self.path)
        self.assertEqual(d["reserved"], {})                   # settled after the answer
        self.assertLessEqual(SC.spent(d), CEILING)

    def test_near_the_cap_the_call_is_refused_before_any_request_and_the_fallback_is_not_asked(self):
        """G (9 Dec 2026 22:50 ET: "test near-cap retry and fallback"): with $1.00 of room (below gpt-6.1-sol's
        reservation, above gemini-2.5-pro's $0.12) the OpenAI call is refused before it is sent and the fallback is
        NOT tried (the owner, 9 Dec 20:40 ET: "No failover change"); the launcher asks once more and stops (its own
        guard, launch._room_to_finish, keeps the editor from being asked below $1.80 at all)."""
        SC.seed({"builder:pp-m1": CEILING - 1.00}, path=self.path, now=NOW)
        rc, rec = self.run_editor()
        self.assertEqual(rc, 3, rec)
        self.assertEqual(self.sent, [])                             # neither OpenAI nor Gemini was sent anything
        self.assertIn("SpendLimit", rec["error"])

    def test_with_the_old_cap_the_same_call_is_refused_before_any_request(self):
        with mock.patch.object(ED, "MAX_TOKENS", 16000):
            rc, rec = self.run_editor()
        self.assertEqual(rc, 3, rec)
        self.assertEqual(self.sent, [])
        self.assertIn("SpendLimit", rec["error"])
        self.assertIn("upper bound 2.70", rec["error"])


if __name__ == "__main__":
    unittest.main()
