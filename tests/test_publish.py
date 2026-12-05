"""Tests of the release assembly (no network):  python3 -I -m unittest discover -s tests"""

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
        self.out.mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def places(self, cc: str) -> int:
        return len(json.loads((self.rel / f"{cc}-places.json").read_text()))

    def test_new_build_replaces_and_others_are_carried(self):
        build(self.out, "bd", 100)
        released(self.prev, "bd", 90)
        released(self.prev, "np", 30)
        fate = publish.publish(self.out, self.prev, self.rel)
        self.assertEqual(fate, {"bd": "new", "np": "carried"})
        self.assertEqual((self.places("bd"), self.places("np")), (100, 30))
        version = json.loads((self.rel / "bd-version.json").read_text())
        self.assertEqual(
            version["files"],
            {"places": "bd-places.json", "place_images": "bd-place_images.json"},
        )
        index = json.loads((self.rel / "index.json").read_text())
        self.assertEqual(sorted(index["countries"]), ["bd", "np"])

    def test_far_fewer_places_keeps_the_previous(self):
        build(self.out, "bd", 50)
        released(self.prev, "bd", 100)
        self.assertEqual(publish.publish(self.out, self.prev, self.rel), {"bd": "kept"})
        self.assertEqual(self.places("bd"), 100)
        self.assertEqual(
            publish.publish(self.out, self.prev, self.rel, force=True), {"bd": "new"}
        )
        self.assertEqual(self.places("bd"), 50)

    def test_first_release_and_partial_builds(self):
        build(self.out, "bd", 10)
        build(self.out, "np", 5, partial=True)
        self.assertEqual(
            publish.publish(self.out, self.prev, self.rel), {"bd": "first"}
        )
        self.assertFalse((self.rel / "np-places.json").exists())


if __name__ == "__main__":
    unittest.main()
