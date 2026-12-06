"""
The country's land and its districts, for deciding which pages are places in the country
and which area each lies in.
"""

import itertools
import math

KM_PER_DEGREE = 111.0


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    a = (
        math.sin((p2 - p1) / 2) ** 2
        + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lon2 - lon1) / 2) ** 2
    )
    return 6371.0 * 2 * math.asin(math.sqrt(a))


class Territory:
    """
    The land the country's district outlines cover (GeoJSON Polygon or MultiPolygon
    features).
    """

    def __init__(self, polygons: list[list[list[tuple[float, float]]]]):
        self.polygons = polygons
        self.boxes = []
        for poly in polygons:
            xs = [x for ring in poly for x, _ in ring]
            ys = [y for ring in poly for _, y in ring]
            self.boxes.append((min(xs), min(ys), max(xs), max(ys)))

    @classmethod
    def of(cls, geojson: dict) -> "Territory":
        polys = []
        for f in geojson.get("features", []):
            g = f.get("geometry") or {}
            parts = (
                g["coordinates"]
                if g.get("type") == "MultiPolygon"
                else [g["coordinates"]]
                if g.get("type") == "Polygon"
                else []
            )
            for poly in parts:
                polys.append(
                    [[(float(x), float(y)) for x, y, *_ in ring] for ring in poly]
                )
        return cls(polys)

    def contains(self, lon: float, lat: float) -> bool:
        for poly, (w, s, e, n) in zip(self.polygons, self.boxes):
            if w <= lon <= e and s <= lat <= n and _inside(poly, lon, lat):
                return True
        return False

    def within(self, lon: float, lat: float, km: float) -> bool:
        """
        On the land, or no further than `km` from an outline (the outlines are
        simplified, so a coast is a few km off).
        """
        if self.contains(lon, lat):
            return True
        kx = KM_PER_DEGREE * max(math.cos(math.radians(lat)), 0.01)
        dlon, dlat = km / kx, km / KM_PER_DEGREE
        for poly, (w, s, e, n) in zip(self.polygons, self.boxes):
            if lon < w - dlon or lon > e + dlon or lat < s - dlat or lat > n + dlat:
                continue
            for ring in poly:
                for (ax, ay), (bx, by) in itertools.pairwise(ring):
                    if _segment_km(lon, lat, ax, ay, bx, by, kx) <= km:
                        return True
        return False

    def distance_km(self, lon: float, lat: float) -> float:
        """How far the point is from the land: 0 on it, else to the nearest outline."""
        if self.contains(lon, lat):
            return 0.0
        kx = KM_PER_DEGREE * max(math.cos(math.radians(lat)), 0.01)
        return min(
            (
                _segment_km(lon, lat, ax, ay, bx, by, kx)
                for poly in self.polygons
                for ring in poly
                for (ax, ay), (bx, by) in itertools.pairwise(ring)
            ),
            default=math.inf,
        )


def _inside(poly, x: float, y: float) -> bool:
    """Even-odd rule over all rings, so a hole is outside."""
    inside = False
    for ring in poly:
        for (ax, ay), (bx, by) in zip(ring, ring[1:] + ring[:1]):
            if (ay > y) != (by > y) and x < (bx - ax) * (y - ay) / (by - ay) + ax:
                inside = not inside
    return inside


def _segment_km(px, py, ax, ay, bx, by, kx) -> float:
    vx, vy = (bx - ax) * kx, (by - ay) * KM_PER_DEGREE
    wx, wy = (px - ax) * kx, (py - ay) * KM_PER_DEGREE
    n = vx * vx + vy * vy
    t = 0.0 if n == 0 else max(0.0, min(1.0, (wx * vx + wy * vy) / n))
    return math.hypot(wx - t * vx, wy - t * vy)
