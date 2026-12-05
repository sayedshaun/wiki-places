"""
A country's districts and divisions, for placing each place in its area: the country's
own outlines when this repo has them (areas/<cc>/), else geoBoundaries (gbOpen, open
licences that allow commercial use): the second and first administrative levels become
districts and divisions, each with a slug made from its name, so a place's `district` is
a stable id of its area.
"""

import itertools
import json
import pathlib
import time
import unicodedata
import urllib.error
import urllib.request

from geo import Territory, haversine_km
from wiki import user_agent

GB = "https://www.geoboundaries.org/api/current/gbOpen"


def slug(name: str) -> str:
    """
    An area's slug: accents dropped, lower case, runs of anything else turned into one
    '-'.
    """
    s = "".join(
        c for c in unicodedata.normalize("NFD", name) if not unicodedata.combining(c)
    )
    out, dash = [], False
    for c in s.lower():
        if "a" <= c <= "z" or "0" <= c <= "9":
            out.append(c)
            dash = False
        elif not dash:
            out.append("-")
            dash = True
    return "".join(out).strip("-")


def read_as_written(name: str) -> str:
    """geoBoundaries sometimes gives UTF-8 read as Latin-1 ('SÃ£o Paulo'): undone."""
    if not any(0x80 <= ord(c) <= 0xFF for c in name) or any(
        ord(c) > 0xFF for c in name
    ):
        return name
    try:
        return name.encode("latin-1").decode("utf-8")
    except UnicodeError:
        return name


def _ring_area(ring) -> float:
    return sum(ax * by - bx * ay for (ax, ay), (bx, by) in itertools.pairwise(ring)) / 2


def centre(polys) -> tuple[float, float]:
    """
    An area's centre: the centroid of its largest ring, or the middle of the widest
    stretch inside on that parallel.
    """
    outer = max((p[0] for p in polys), key=lambda r: abs(_ring_area(r)))
    a = _ring_area(outer)
    cx = cy = 0.0
    for (ax, ay), (bx, by) in itertools.pairwise(outer):
        f = ax * by - bx * ay
        cx += (ax + bx) * f
        cy += (ay + by) * f
    if a:
        cx, cy = cx / (6 * a), cy / (6 * a)
    else:
        cx, cy = outer[0]
    if Territory(polys).contains(cx, cy):
        return cx, cy
    xs = sorted(
        x1 + (cy - y1) / (y2 - y1) * (x2 - x1)
        for (x1, y1), (x2, y2) in itertools.pairwise(outer)
        if (y1 <= cy < y2) or (y2 <= cy < y1)
    )
    pairs = [xs[i : i + 2] for i in range(0, len(xs) - 1, 2)]
    if pairs:
        best = max(pairs, key=lambda p: p[1] - p[0])
        return (best[0] + best[1]) / 2, cy
    return outer[0]


class Area:
    def __init__(self, slug: str, name: str, polys, division: str = ""):
        self.slug, self.name, self.polys, self.division = slug, name, polys, division
        self.land = Territory(polys)
        self.lon, self.lat = centre(polys)


class Areas:
    """The districts (each with its division) and the land they cover."""

    def __init__(self, districts: list[Area]):
        if not districts:
            raise ValueError("no districts")
        self.districts = districts
        self.territory = Territory([p for d in districts for p in d.polys])

    def district_of(self, lon: float, lat: float) -> Area:
        """
        The district the point lies in; for a point just off the outlines (a coast, an
        island they left out), the one with the nearest centre.
        """
        for d in self.districts:
            if d.land.contains(lon, lat):
                return d
        return min(self.districts, key=lambda d: haversine_km(lat, lon, d.lat, d.lon))

    @classmethod
    def bundled(cls, data: pathlib.Path) -> "Areas":
        """
        From a folder like areas/bd/: districts.json (slug, division) and
        geo/districts.geojson (outlines by slug).
        """
        meta = {d["slug"]: d for d in json.loads((data / "districts.json").read_text())}
        out = []
        for f in json.loads((data / "geo/districts.geojson").read_text())["features"]:
            s = f["properties"]["slug"]
            polys = _polys(f["geometry"])
            if s in meta and polys:
                out.append(
                    Area(s, meta[s].get("name", s), polys, meta[s].get("division", ""))
                )
        return cls(out)

    @classmethod
    def geoboundaries(cls, iso3: str, cache: pathlib.Path, log=print) -> "Areas":
        """
        Downloaded (and kept in `cache`) as: ADM1 + ADM2 when both exist, else ADM0 +
        ADM1, else the country alone.
        """
        adm0 = _level(iso3, "ADM0", cache, log)
        if adm0 is None:
            raise LookupError(f"geoBoundaries has no outline for {iso3}")
        adm1 = _level(iso3, "ADM1", cache, log)
        adm2 = _level(iso3, "ADM2", cache, log) if adm1 else None
        top, bottom = (
            (adm1, adm2) if adm1 and adm2 else (adm0, adm1) if adm1 else (adm0, adm0)
        )
        divisions = _areas(top)
        districts = _areas(bottom)
        for d in districts:
            home = next((v for v in divisions if v.land.contains(d.lon, d.lat)), None)
            d.division = (
                home
                or min(
                    divisions, key=lambda v: haversine_km(d.lat, d.lon, v.lat, v.lon)
                )
            ).slug
        _name_twins(districts)
        return cls(districts)


def _polys(geometry: dict):
    t, c = geometry.get("type"), geometry.get("coordinates")
    parts = c if t == "MultiPolygon" else [c] if t == "Polygon" else []
    polys = []
    for poly in parts:
        rings = [
            [(float(p[0]), float(p[1])) for p in ring]
            for ring in poly
            if len(ring) >= 4
        ]
        if rings:
            polys.append(rings)
    return polys


def _name_twins(districts: list[Area]) -> None:
    """
    Districts that share a name get their division's slug instead of a number
    ('sao-sebastiao-sao-paulo', not 'sao-sebastiao-2').
    """
    bases = [getattr(d, "base", d.slug) for d in districts]
    twins = {b for b in bases if bases.count(b) > 1}
    used: set[str] = set()
    for d, base in zip(districts, bases):
        first = f"{base}-{d.division}" if base in twins and d.division else base
        s, n = first, 2
        while s in used:
            s, n = f"{first}-{n}", n + 1
        used.add(s)
        d.slug = s


def _areas(features: list[dict]) -> list[Area]:
    """Areas with slugs unique in the level, numbered in order ('north', 'north-2')."""
    used: set[str] = set()
    out = []
    for i, f in enumerate(features):
        polys = _polys(f.get("geometry") or {})
        if not polys:
            continue
        name = (
            read_as_written(
                str((f.get("properties") or {}).get("shapeName") or "").strip()
            )
            or f"Area {i + 1}"
        )
        base = slug(name) or f"area-{i + 1}"
        s, n = base, 2
        while s in used:
            s, n = f"{base}-{n}", n + 1
        used.add(s)
        area = Area(s, name, polys)
        area.base = base
        out.append(area)
    return out


def _get(url: str) -> bytes | None:
    wait = 5.0
    for _ in range(5):
        try:
            with urllib.request.urlopen(
                urllib.request.Request(url, headers={"User-Agent": user_agent()}),
                timeout=300,
            ) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            if e.code < 500 and e.code != 429:
                raise
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            pass
        time.sleep(wait)
        wait *= 2
    raise RuntimeError(f"no answer from {url}")


def _level(iso3: str, adm: str, cache: pathlib.Path, log) -> list[dict] | None:
    """
    One level's features (its simplified outlines), kept in `cache`; None when
    geoBoundaries has no such level.
    """
    f = cache / f"{iso3}-{adm}.json"
    if f.exists():
        data = json.loads(f.read_text())
        return data or None
    meta_raw = _get(f"{GB}/{iso3}/{adm}/")
    features: list = []
    if meta_raw:
        meta = json.loads(meta_raw)
        url = meta.get("simplifiedGeometryGeoJSON") or meta.get("gjDownloadURL")
        if url:
            log(f"  geoBoundaries {iso3} {adm}")
            body = _get(url)
            features = json.loads(body).get("features", []) if body else []
    cache.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(features))
    return features or None
