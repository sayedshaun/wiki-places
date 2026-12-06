"""
Turns what was fetched from Wikipedia and Wikidata into the snapshot's files. Pure: no
network, so the tests can run it.

Each place carries its lead text (`summary`) and where it came from (`text_source`):
whoever shows the text must show that credit with its CC BY-SA licence.
"""

import html
import re
from collections import Counter

from geo import Territory

TEXT_LICENSE = {
    "name": "CC BY-SA 4.0",
    "url": "https://creativecommons.org/licenses/by-sa/4.0/",
}

# how far from the country's land a place without a country tag may lie
NEAR_KM = 10.0


def place_id(r: dict) -> str:
    """
    English pages are "wp-<page id>", stable while the page lives; other languages get
    their own prefix ("bnwp-<page id>").
    """
    return f"wp-{r['pageid']}" if r["wiki"] == "en" else f"{r['wiki']}wp-{r['pageid']}"


def belongs(
    code: str | None, lon: float, lat: float, country: str, territory: Territory | None
) -> bool:
    """
    Wikipedia's own country tag is trusted when it is this country's; a neighbour's tag
    needs the point on the land.
    """
    if territory is None:
        return True
    if code and code.lower() == country.lower():
        return True
    if code:
        return territory.contains(lon, lat)
    return territory.within(lon, lat, NEAR_KM)


def select(
    records: list[dict],
    country: str,
    not_a_sight: list[str],
    territory: Territory | None,
    wd: dict,
    fixes: dict,
    whole_words: list[str] = (),
) -> list[dict]:
    """
    The pages that become places, in the order given (English pages first, then the
    local language's, each in the order of the types). A page found under several types
    keeps the first; a local page whose Wikidata item has an English page, or no English
    name, is left out (the names are English). Coordinates come from Wikipedia, else
    Wikidata, else the fixes file. A description is no sight when it holds one of
    `not_a_sight` anywhere ("universit") or one of `whole_words` as a word.
    """
    words = [w.lower() for w in not_a_sight if w.strip()]
    whole = (
        re.compile(
            r"\b(?:"
            + "|".join(re.escape(w.lower()) for w in whole_words if w.strip())
            + r")\b"
        )
        if any(w.strip() for w in whole_words)
        else None
    )
    hide = set(fixes.get("hide", []))
    rename = fixes.get("rename", {})
    moved = fixes.get("coordinates", {})
    kept: list[dict] = []
    ids: set[str] = set()
    qids: set[str] = set()
    for r in records:
        rid = place_id(r)
        q = r.get("qid")
        if rid in ids or (q and q in qids) or rid in hide or (q and q in hide):
            continue
        info = wd.get(q, {}) if q else {}
        english = r["wiki"] == "en"
        name = r["title"] if english else info.get("label")
        # a local page's own description is in its own language: only an English one is
        # shown
        desc = r.get("description") if english else info.get("description")
        if not name or name.startswith(("List of", "Category:")):
            continue
        if desc and (
            any(w in desc.lower() for w in words)
            or (whole and whole.search(desc.lower()))
        ):
            continue
        lat, lon, source = r.get("lat"), r.get("lon"), "wikipedia"
        if lat is None and info.get("coord"):
            (lat, lon), source = info["coord"], "wikidata"
        fixed = moved.get(rid) or (moved.get(q) if q else None)
        if fixed:
            (lon, lat), source = fixed, "fixed"
        if lat is None or lon is None:
            continue
        code = r.get("coord_country") if source == "wikipedia" else None
        if source != "fixed" and not belongs(code, lon, lat, country, territory):
            continue
        ids.add(rid)
        if q:
            qids.add(q)
        kept.append(
            {
                **r,
                "id": rid,
                "name": rename.get(rid) or (rename.get(q) if q else None) or name,
                "desc_en": desc,
                "lat": lat,
                "lon": lon,
                "coord_source": source,
                "sites": info.get("sites", 0),
                # Wikidata's photos, for a page whose own photo is missing or not free
                "wd_image": commons_name(info.get("image")),
                "wd_views": [commons_name(v) for v in info.get("views", [])],
            }
        )
    return kept


def reach(r: dict) -> tuple[int, float]:
    """
    How widely known a place is: the number of Wikipedias with a page on it (Wikidata),
    then how much its English page is read.
    """
    return (r.get("sites") or 0, r.get("popularity") or 0.0)


def popularity_tiers(kept: list[dict]) -> dict[str, int]:
    """
    Popularity 2 to 5 from each place's reach, ranked across the whole country (every
    language alike): the top 2.5% get 5, the next 7.5% 4, the next 25% 3, the rest 2.
    """
    ranked = sorted(kept, key=reach, reverse=True)
    n = len(ranked)
    return {
        r["id"]: 5 if i < n * 0.025 else 4 if i < n * 0.10 else 3 if i < n * 0.35 else 2
        for i, r in enumerate(ranked)
    }


def cap(kept: list[dict], types: list[dict]) -> list[dict]:
    """
    At most a type's `max` places of that type, the best known ones, in their order
    (Lakes of Belarus has hundreds of pages).
    """
    drop: set[str] = set()
    for i, t in enumerate(types):
        if not t.get("max"):
            continue
        mine = sorted((r for r in kept if r["type"] == i), key=reach, reverse=True)
        drop |= {r["id"] for r in mine[t["max"] :]}
    return [r for r in kept if r["id"] not in drop]


def slugify(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def plain(text: str) -> str:
    """A Commons author field is HTML (a link to the user page): its text only."""
    return re.sub(
        r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", text or ""))
    ).strip()


def commons_name(name: str | None) -> str:
    """A file name as Wikipedia's pages give it: underscores, no "File:"."""
    return (name or "").removeprefix("File:").replace(" ", "_")


def photo_choices(r: dict) -> list[str]:
    """
    Where a place whose page has no usable photo looks next, in order: Wikidata's
    photo, then its photo of the place's inside or at night.
    """
    files = [r.get("wd_image"), *r.get("wd_views", [])]
    return list(dict.fromkeys(f for f in files if f))


PHOTO_TYPES = (".jpg", ".jpeg", ".png", ".webp", ".tif", ".tiff")
# a picture used for this many places of a country is a general one (a map of the
# country, a symbol), not a photo of any of them
SHARED = 3


def is_photo(name: str, not_a_photo: list[str]) -> bool:
    """A photo file, not a drawing, video, map, flag or logo (by words in its name)."""
    low = name.lower().replace("_", " ")
    if not low.endswith(PHOTO_TYPES):
        return False
    return not any(
        re.search(r"(^|[^a-z])" + re.escape(w.replace("_", " ")) + r"($|[^a-z])", low)
        for w in not_a_photo
    )


def usable(img: dict | None) -> bool:
    """A photo is only shown with its licence, so one without a licence is left out."""
    return bool(img and img.get("thumb") and img.get("license"))


def build(
    kept: list[dict],
    types: list[dict],
    area_of,
    summaries: dict,
    images: dict,
    not_a_photo: list[str] = (),
) -> tuple[list[dict], dict]:
    """
    The places file and the photo file. `area_of(lon, lat)` gives a point's (district,
    division) slugs; `summaries` and `images` are keyed by (language, page id) and
    (language, file name). A place's photo is its page's, else the first of its
    `more_photos` (keyed by ("commons", file name)) that has a licence and is a photo:
    not a map, flag or logo (`not_a_photo`), nor a picture shared by SHARED places.
    """
    choices: dict[str, list[tuple[str, dict]]] = {}
    for r in kept:
        keys = [(r["wiki"], r.get("image"))] + [
            ("commons", f) for f in r.get("more_photos", [])
        ]
        choices[r["id"]] = [
            (key[1], images[key])
            for key in keys
            if key[1]
            and usable(images.get(key))
            and is_photo(key[1], list(not_a_photo))
        ]
    uses = Counter(n for c in choices.values() for n in {name for name, _ in c})
    tiers = popularity_tiers(kept)
    places: list[dict] = []
    photos: dict[str, dict] = {}
    slugs: set[str] = set()
    for r in kept:
        t = types[r["type"]]
        district, division = area_of(r["lon"], r["lat"])
        slug = slugify(r["name"]) or r["id"]
        if slug in slugs:
            slug = f"{slug}-{r['pageid']}"
        slugs.add(slug)
        desc = r.get("desc_en")
        page = f"https://{r['wiki']}.wikipedia.org/?curid={r['pageid']}"
        summary = summaries.get((r["wiki"], r["pageid"]), "")
        place = {
            "id": r["id"],
            "slug": slug,
            "name": r["name"],
            "district": district,
            "division": division,
            "latitude": r["lat"],
            "longitude": r["lon"],
            "coordinate_source": r["coord_source"],
            "category": t["category"],
            "categories": [t["category"]],
            "description": desc[:1].upper() + desc[1:]
            if desc
            else t["label"].removesuffix("s"),
            "popularity": tiers.get(r["id"], 2),
            "tags": [t["label"]],
            "sources": [
                {
                    "title": "Wikipedia"
                    if r["wiki"] == "en"
                    else f"Wikipedia ({r['wiki']})",
                    "url": page,
                }
            ],
            "wikipedia": f"{r['wiki']}:{r['title']}",
            "summary": summary,
            "summary_lang": r["wiki"] if summary else "",
            "text_source": {
                "title": r["title"],
                "url": page,
                "license": TEXT_LICENSE["name"],
                "license_url": TEXT_LICENSE["url"],
            },
        }
        place["wikidata"] = r.get("qid") or ""
        places.append(place)
        img = next((i for name, i in choices[r["id"]] if uses[name] < SHARED), None)
        if img:
            # without the tracking query Wikimedia adds to thumbnail links (?utm_…)
            large = img["thumb"].split("?", 1)[0]
            # Wikimedia makes a 500 px copy only of a photo wider than that; a small
            # original is its own thumbnail
            small = (
                large.replace("/960px-", "/500px-")
                if img.get("thumb_width", 0) >= 960
                else large
            )
            photos[r["id"]] = {
                "author": plain(img.get("artist", "")),
                "license": img.get("license") or "",
                "license_url": img.get("license_url") or "",
                "page": img.get("page") or "",
                "url": small,
                "url_large": large,
            }
    return places, photos
