"""Tests of the release steps (no network):  python3 -I -m unittest discover -s tests"""

import json
import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "scripts"))

import publish


def build(root: pathlib.Path, cc: str, places: int, partial: bool = False) -> None:
    d = root / cc
    d.mkdir(parents=True)
    files = {
        "places": "places-aaaaaaaaaaaa.json",
        "place_images": "place_images-bbbbbbbbbbbb.json",
    }
    (d / files["places"]).write_text(
        json.dumps([{"id": f"wp-{i}"} for i in range(places)])
    )
    (d / files["place_images"]).write_text("{}")
    (d / "version.json").write_text(
        json.dumps(
            {
                "country": cc.upper(),
                "built": "2027-01-01T00:00:00Z",
                "places": places,
                "photos": 0,
                "files": files,
                "partial": partial,
            }
        )
    )


def released(root: pathlib.Path, cc: str, places: int) -> None:
    root.mkdir(parents=True, exist_ok=True)
    (root / f"{cc}-places.json").write_text(json.dumps([{"id": "old"}] * places))
    (root / f"{cc}-place_images.json").write_text("{}")
    (root / f"{cc}-version.json").write_text(
        json.dumps(
            {
                "country": cc.upper(),
                "built": "2026-12-01T00:00:00Z",
                "places": places,
                "photos": 0,
                "files": publish.names(cc),
            }
        )
    )


class PublishTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = pathlib.Path(self.tmp.name)
        self.out, self.prev, self.rel = root / "out", root / "prev", root / "release"
        self.cur = root / "cur"
        self.out.mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def places(self, cc: str) -> int:
        return len(json.loads((self.rel / f"{cc}-places.json").read_text()))

    def test_stage_names_the_files_the_release_way(self):
        build(self.out, "bd", 100)
        released(self.prev, "bd", 90)
        self.assertEqual(publish.stage("bd", self.out, self.prev, self.rel), "new")
        self.assertEqual(self.places("bd"), 100)
        version = json.loads((self.rel / "bd-version.json").read_text())
        self.assertEqual(
            version["files"],
            {"places": "bd-places.json", "place_images": "bd-place_images.json"},
        )

    def test_stage_refuses_far_fewer_places(self):
        build(self.out, "bd", 50)
        released(self.prev, "bd", 100)
        self.assertEqual(publish.stage("bd", self.out, self.prev, self.rel), "refused")
        self.assertFalse((self.rel / "bd-places.json").exists())
        self.assertEqual(
            publish.stage("bd", self.out, self.prev, self.rel, force=True), "new"
        )

    def test_stage_first_partial_and_missing(self):
        build(self.out, "bd", 10)
        build(self.out, "np", 5, partial=True)
        self.assertEqual(publish.stage("bd", self.out, self.prev, self.rel), "first")
        self.assertEqual(publish.stage("np", self.out, self.prev, self.rel), "partial")
        self.assertEqual(publish.stage("in", self.out, self.prev, self.rel), "none")

    def test_finish_in_progress_lists_only_what_is_built(self):
        released(self.cur, "bd", 100)
        released(self.prev, "np", 30)
        state = publish.finish(self.cur, self.prev, self.rel, ["bd", "np"], False)
        self.assertEqual(state, {"bd": "built", "np": "missing"})
        index = json.loads((self.rel / "index.json").read_text())
        self.assertEqual(
            (index["complete"], sorted(index["countries"])), (False, ["bd"])
        )
        self.assertFalse((self.rel / "np-places.json").exists())

    def test_finish_complete_carries_the_rest(self):
        released(self.cur, "bd", 100)
        released(self.prev, "np", 30)
        state = publish.finish(self.cur, self.prev, self.rel, ["bd", "np", "in"], True)
        self.assertEqual(state, {"bd": "built", "np": "carried", "in": "missing"})
        self.assertEqual(self.places("np"), 30)
        index = json.loads((self.rel / "index.json").read_text())
        self.assertEqual(
            (index["complete"], sorted(index["countries"])), (True, ["bd", "np"])
        )


if __name__ == "__main__":
    unittest.main()
