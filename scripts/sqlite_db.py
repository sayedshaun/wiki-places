"""
One country's places and photos as a single SQLite database: the file a release holds
for each country (gzipped, `<cc>.sqlite.gz`).

  places        one row per place; the list fields (categories, tags, sources) are JSON
                arrays, readable with SQLite's json_each()
  photos        at most one per place (place_id), with its author and licence
  place_search  full-text search (FTS4) over name, description and summary;
                rowid = places.rowid
  meta          key/value: format, schema, country, built, counts, credits, and the
                licence of every summary (text_license, text_license_url)

Standard library only. FTS4 rather than FTS5, because every Android's SQLite has it.
"""

import gzip
import json
import pathlib
import sqlite3

SCHEMA = 2

# every field of a place, in column order; text_source is kept as two columns, and its
# licence, the same for every place, once in meta
PLACE_COLUMNS = (
    "id",
    "slug",
    "name",
    "district",
    "division",
    "latitude",
    "longitude",
    "coordinate_source",
    "category",
    "categories",
    "description",
    "popularity",
    "tags",
    "sources",
    "wikipedia",
    "wikidata",
    "summary",
    "summary_lang",
    "text_source_title",
    "text_source_url",
)
JSON_COLUMNS = ("categories", "tags", "sources")
TEXT_SOURCE = {"text_source_title": "title", "text_source_url": "url"}
# text_source's licence fields, and their keys in meta
TEXT_LICENSE = {"license": "text_license", "license_url": "text_license_url"}
PHOTO_COLUMNS = ("author", "license", "license_url", "page", "url", "url_large")

DDL = """
CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE places (
    id TEXT PRIMARY KEY,
    slug TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    district TEXT NOT NULL,
    division TEXT NOT NULL,
    latitude REAL NOT NULL,
    longitude REAL NOT NULL,
    coordinate_source TEXT NOT NULL,
    category TEXT NOT NULL,
    categories TEXT NOT NULL,
    description TEXT NOT NULL,
    popularity INTEGER NOT NULL,
    tags TEXT NOT NULL,
    sources TEXT NOT NULL,
    wikipedia TEXT NOT NULL,
    wikidata TEXT NOT NULL,
    summary TEXT NOT NULL,
    summary_lang TEXT NOT NULL,
    text_source_title TEXT NOT NULL,
    text_source_url TEXT NOT NULL
);
CREATE INDEX places_district ON places (district);
CREATE INDEX places_division ON places (division);
CREATE INDEX places_category ON places (category);
CREATE INDEX places_popularity ON places (popularity);
CREATE TABLE photos (
    place_id TEXT PRIMARY KEY REFERENCES places (id),
    author TEXT NOT NULL,
    license TEXT NOT NULL,
    license_url TEXT NOT NULL,
    page TEXT NOT NULL,
    url TEXT NOT NULL,
    url_large TEXT NOT NULL
);
CREATE VIRTUAL TABLE place_search USING fts4 (
    content="places", name, description, summary, tokenize=unicode61
);
"""


def _row(place: dict) -> tuple:
    extra = set(place) - set(PLACE_COLUMNS) - {"text_source"}
    source = place.get("text_source") or {}
    extra |= {f"text_source.{k}" for k in source} - {
        f"text_source.{k}" for k in (*TEXT_SOURCE.values(), *TEXT_LICENSE)
    }
    if extra:
        raise ValueError(f"place fields without a column: {sorted(extra)}")
    out = []
    for col in PLACE_COLUMNS:
        if col in TEXT_SOURCE:
            v = source.get(TEXT_SOURCE[col], "")
        elif col in JSON_COLUMNS:
            v = json.dumps(place.get(col) or [], ensure_ascii=False)
        else:
            v = place.get(col)
            v = "" if v is None else v
        out.append(v)
    return tuple(out)


def write(path: pathlib.Path, places: list[dict], photos: dict, meta: dict) -> None:
    """
    A new database at `path` (replaced if there is one). The summaries' licence goes
    into meta once; places with different ones are an error.
    """
    licences = {
        tuple((p.get("text_source") or {}).get(k, "") for k in TEXT_LICENSE)
        for p in places
        if (p.get("text_source") or {}).get("license")
    }
    if len(licences) > 1:
        raise ValueError(f"summaries under different licences: {sorted(licences)}")
    meta = {**meta, **dict(zip(TEXT_LICENSE.values(), next(iter(licences), ())))}
    path = pathlib.Path(path)
    path.unlink(missing_ok=True)
    db = sqlite3.connect(path)
    try:
        db.executescript(DDL)
        db.executemany(
            "INSERT INTO meta VALUES (?, ?)",
            [
                ("schema", str(SCHEMA)),
                *(
                    (
                        k,
                        v
                        if isinstance(v, str)
                        else json.dumps(v, ensure_ascii=False, sort_keys=True),
                    )
                    for k, v in sorted(meta.items())
                ),
            ],
        )
        db.executemany(
            f"INSERT INTO places VALUES ({', '.join('?' * len(PLACE_COLUMNS))})",
            [_row(p) for p in places],
        )
        db.executemany(
            f"INSERT INTO photos VALUES (?, {', '.join('?' * len(PHOTO_COLUMNS))})",
            [
                (pid, *(photo.get(c) or "" for c in PHOTO_COLUMNS))
                for pid, photo in sorted(photos.items())
            ],
        )
        db.execute(
            "INSERT INTO place_search (docid, name, description, summary) "
            "SELECT rowid, name, description, summary FROM places"
        )
        db.execute("INSERT INTO place_search (place_search) VALUES ('optimize')")
        db.commit()
        db.execute("VACUUM")
    finally:
        db.close()


def read(path: pathlib.Path) -> tuple[list[dict], dict, dict]:
    """The places, photos and meta of a database, in the shape write() was given."""
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    try:
        places = []
        for r in db.execute("SELECT * FROM places ORDER BY rowid"):
            p = {}
            for col in PLACE_COLUMNS:
                if col in TEXT_SOURCE:
                    p.setdefault("text_source", {})[TEXT_SOURCE[col]] = r[col]
                elif col in JSON_COLUMNS:
                    p[col] = json.loads(r[col])
                else:
                    p[col] = r[col]
            places.append(p)
        photos = {
            r["place_id"]: {c: r[c] for c in PHOTO_COLUMNS}
            for r in db.execute("SELECT * FROM photos")
        }
        meta = {r["key"]: r["value"] for r in db.execute("SELECT * FROM meta")}
    finally:
        db.close()
    if "text_license" in meta:
        for p in places:
            p["text_source"] |= {k: meta[m] for k, m in TEXT_LICENSE.items()}
    return places, photos, meta


def gzip_to(src: pathlib.Path, dest: pathlib.Path) -> None:
    """`src` gzipped into `dest`, the same bytes every time for the same database."""
    with (
        open(src, "rb") as f,
        open(dest, "wb") as raw,
        gzip.GzipFile(
            filename="", mode="wb", fileobj=raw, mtime=0, compresslevel=9
        ) as g,
    ):
        while chunk := f.read(1 << 20):
            g.write(chunk)
