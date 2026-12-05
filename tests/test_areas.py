"""
Tests of how a country's areas are read (no network: geoBoundaries' files are written
into the cache first).
"""

import json
import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "scripts"))

from areas import Areas, read_as_written, slug


def square(name, x, y, size=1.0):
    ring = [[x, y], [x + size, y], [x + size, y + size], [x, y + size], [x, y]]
    return {
        "properties": {"shapeName": name},
        "geometry": {"type": "Polygon", "coordinates": [ring]},
    }


class SlugTest(unittest.TestCase):
    def test_the_apps_slugs(self):
        self.assertEqual(slug("Cox's Bazar"), "cox-s-bazar")
        self.assertEqual(slug("São Paulo"), "sao-paulo")
        self.assertEqual(slug("  Île-de-France "), "ile-de-france")
        self.assertEqual(read_as_written("SÃ£o Paulo"), "São Paulo")
        self.assertEqual(read_as_written("Dhaka"), "Dhaka")


class GeoBoundariesTest(unittest.TestCase):
    def cache(self, levels):
        d = pathlib.Path(tempfile.mkdtemp())
        for adm, features in levels.items():
            (d / f"XXX-{adm}.json").write_text(json.dumps(features))
        return d

    def test_two_levels_twins_named_by_division(self):
        cache = self.cache(
            {
                "ADM0": [square("Country", 0, 0, 2)],
                "ADM1": [square("West", 0, 0, 1), square("East", 1, 0, 1)],
                "ADM2": [
                    square("North", 0, 1, 1),
                    square("North", 1, 1, 1),
                    square("South", 0, 0, 1),
                ],
            }
        )
        areas = Areas.geoboundaries("XXX", cache)
        self.assertEqual(
            [(d.slug, d.division) for d in areas.districts],
            [("north-west", "west"), ("north-east", "east"), ("south", "west")],
        )
        self.assertEqual(areas.district_of(1.5, 1.5).slug, "north-east")
        # just off the land: the district with the nearest centre
        self.assertEqual(areas.district_of(-0.1, 0.4).slug, "south")

    def test_twins_in_one_division_are_numbered(self):
        cache = self.cache(
            {
                "ADM0": [square("Country", 0, 0, 2)],
                "ADM1": [square("West", 0, 0, 2)],
                "ADM2": [square("Mill", 0, 0, 1), square("Mill", 1, 1, 1)],
            }
        )
        areas = Areas.geoboundaries("XXX", cache)
        self.assertEqual(
            [d.slug for d in areas.districts], ["mill-west", "mill-west-2"]
        )

    def test_one_level_uses_the_country_as_its_division(self):
        cache = self.cache(
            {
                "ADM0": [square("Isle", 0, 0, 1)],
                "ADM1": [square("Parish", 0, 0, 1)],
                "ADM2": [],
            }
        )
        areas = Areas.geoboundaries("XXX", cache)
        self.assertEqual(
            [(d.slug, d.division) for d in areas.districts], [("parish", "isle")]
        )


if __name__ == "__main__":
    unittest.main()
