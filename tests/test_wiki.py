"""Tests of the request loop (no network):  python3 -I -m unittest discover -s tests"""

import io
import json
import pathlib
import sys
import unittest
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "scripts"))

import wiki


def answers(*bodies):
    """urlopen stand-in that gives the bodies in turn."""
    it = iter(bodies)
    return lambda *a, **k: io.BytesIO(json.dumps(next(it)).encode())


BUSY = {"error": {"code": "maxlag", "lag": 7}}


@mock.patch.dict("os.environ", {"WIKI_PLACES_CONTACT": "test"})
class WaitTest(unittest.TestCase):
    def test_busy_server_is_waited_for_without_using_up_tries(self):
        w = wiki.Wiki(pause=0, tries=2, log=lambda *_: None)
        with (
            mock.patch("urllib.request.urlopen", answers(*[BUSY] * 5, {"ok": 1})),
            mock.patch("time.sleep") as sleep,
        ):
            self.assertEqual(w.get("https://example.org/w/api.php")["ok"], 1)
        self.assertEqual(
            len(sleep.call_args_list), 6 + 5
        )  # a pause before each of 6 requests, and 5 waits

    def test_patience_runs_out(self):
        w = wiki.Wiki(pause=0, patience=20, log=lambda *_: None)
        with (
            mock.patch("urllib.request.urlopen", answers(*[BUSY] * 10)),
            mock.patch("time.sleep"),
            self.assertRaisesRegex(RuntimeError, "still busy"),
        ):
            w.get("https://example.org/w/api.php")


if __name__ == "__main__":
    unittest.main()
