#!/usr/bin/env python3
"""
The release side of the monthly run, in two steps (see .github/workflows/monthly.yml).

Each month has its own release, `snapshot-YYYY-MM`, a pre-release while it is built. A
country's files are added to it as soon as that country is built, so a run that stops
loses nothing: the next run (the next day's, or one started by hand) builds only the
countries the month's release does not hold yet. The previous month's release stays the
latest, complete set until the new one is finished.

  stage   one country, right after its build: its files under the release's names,
          checked against the latest release. A new build with under 80% of the
          latest release's places is refused (exit 1, nothing staged): something
          broke.
            python3 -I scripts/publish.py stage bd \
                --built out --previous prev --release release

  finish  the month: index.json and the notes, from the version files the month's
          release holds (cur/). When it is complete, the countries it lacks (refused,
          or failing to the end) get the previous release's files (prev/).
            python3 -I scripts/publish.py finish --current cur --previous prev \
                --release release --countries "bd np" [--complete]

Every country's release names: <cc>.sqlite.gz (its places and photos in one SQLite
database, see scripts/sqlite_db.py) and <cc>-version.json (when it was built, its
counts, the database's size and sha256); and index.json for all.
"""

import argparse
import datetime
import hashlib
import json
import pathlib
import shutil
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import sqlite_db

MIN_SHARE = 0.8
FORMAT = 2


def db_name(cc: str) -> str:
    """The release's database file of one country."""
    return f"{cc}.sqlite.gz"


def files_of(cc: str) -> list[str]:
    return [db_name(cc), f"{cc}-version.json"]


def package(
    cc: str, places: list[dict], photos: dict, version: dict, release: pathlib.Path
) -> dict:
    """
    One country's places and photos into `release` as <cc>.sqlite.gz, with its
    <cc>-version.json; returns that version.
    """
    release.mkdir(parents=True, exist_ok=True)
    version = {
        k: v for k, v in version.items() if k not in ("files", "db_bytes", "db_sha256")
    }
    version["format"] = FORMAT
    with tempfile.TemporaryDirectory() as tmp:
        db = pathlib.Path(tmp) / f"{cc}.sqlite"
        sqlite_db.write(db, places, photos, version)
        sqlite_db.gzip_to(db, release / db_name(cc))
    data = (release / db_name(cc)).read_bytes()
    version |= {
        "files": {"db": db_name(cc)},
        "db_bytes": len(data),
        "db_sha256": hashlib.sha256(data).hexdigest(),
    }
    (release / f"{cc}-version.json").write_text(
        json.dumps(version, ensure_ascii=False, indent=1) + "\n"
    )
    return version


def stage(
    cc: str,
    built: pathlib.Path,
    prev: pathlib.Path,
    release: pathlib.Path,
    force: bool = False,
) -> str:
    """
    One country's new build into `release` under the release's names: 'new', 'first',
    'refused', 'partial' or 'none' (no places).
    """
    d = built / cc
    if not (d / "version.json").exists():
        print(f"{cc}: no build (no places, or it failed)")
        return "none"
    new = json.loads((d / "version.json").read_text())
    if new.get("partial"):
        print(f"{cc}: a partial build (--only or --no-local): not published")
        return "partial"
    old_file = prev / f"{cc}-version.json"
    old = json.loads(old_file.read_text()) if old_file.exists() else None
    if old and new["places"] < old["places"] * MIN_SHARE and not force:
        print(
            f"{cc}: refused: {new['places']} places, under {MIN_SHARE:.0%} of the "
            f"latest release's {old['places']}"
        )
        return "refused"
    package(
        cc,
        json.loads((d / new["files"]["places"]).read_text()),
        json.loads((d / new["files"]["place_images"]).read_text()),
        new,
        release,
    )
    print(
        f"{cc}: {old['places']} → {new['places']} places"
        if old
        else f"{cc}: first release, {new['places']} places"
    )
    return "new" if old else "first"


def finish(
    current: pathlib.Path,
    prev: pathlib.Path,
    release: pathlib.Path,
    countries: list[str],
    complete: bool,
) -> dict[str, str]:
    """
    Writes index.json and notes.md for the month's release into `release`; when
    `complete`, also the previous release's files of every wanted country the month
    lacks. Returns each country's state: 'built' (this month), 'carried' (previous
    files, now copied), 'missing' (none yet; when complete, it has none anywhere).
    """
    release.mkdir(parents=True, exist_ok=True)
    versions: dict[str, dict] = {}
    state: dict[str, str] = {}
    for f in sorted(current.glob("??-version.json")) if current.exists() else []:
        versions[f.name[:2]], state[f.name[:2]] = json.loads(f.read_text()), "built"
    for cc in countries:
        if cc in state:
            continue
        if complete and all((prev / n).exists() for n in files_of(cc)):
            for n in files_of(cc):
                shutil.copy(prev / n, release / n)
            versions[cc] = json.loads((prev / f"{cc}-version.json").read_text())
            state[cc] = "carried"
        else:
            state[cc] = "missing"

    index = {
        "format": FORMAT,
        "updated": datetime.datetime.now(datetime.UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "complete": complete,
        "countries": {
            cc: {
                "built": v["built"],
                "places": v["places"],
                "photos": v["photos"],
                "file": (v.get("files") or {}).get("db", db_name(cc)),
                "bytes": v.get("db_bytes"),
                "sha256": v.get("db_sha256"),
            }
            for cc, v in sorted(versions.items())
        },
    }
    (release / "index.json").write_text(
        json.dumps(index, ensure_ascii=False, indent=1) + "\n"
    )

    label = {"built": "built this month", "carried": "previous month's files"}
    rows = [
        (
            f"| {v['country']} | {v['places']} | {v['photos']} | {v['built']} | "
            f"{label[state[cc]]} |"
        )
        for cc, v in sorted(versions.items())
    ]
    missing = sorted(cc for cc, s in state.items() if s == "missing")
    if complete:
        head = (
            "Places from Wikipedia and Wikidata, one SQLite database per country: "
            "`<cc>.sqlite.gz` (places, photos and a search index), with "
            "`<cc>-version.json`; `index.json` lists them."
        )
    else:
        head = (
            f"**Being built.** {len(versions)} of {len(countries)} countries so far; "
            "the run carries on until all are done. "
            "Until then the previous release is the latest complete one."
        )
    lines = [
        head,
        "",
        "| Country | Places | Photos | Built | |",
        "|---|---|---|---|---|",
        *rows,
        "",
    ]
    if missing:
        lines += [
            f"{'No data' if complete else 'Not built yet'}: {' '.join(missing)}",
            "",
        ]
    lines.append(
        "Text: Wikipedia, CC BY-SA 4.0 (each place's `text_source`). Facts: Wikidata, "
        "CC0. Areas: geoBoundaries, CC BY 4.0. "
        "Photos are links to Wikimedia Commons, each under its own licence. The data "
        "files are under CC BY-SA 4.0: see DATA_LICENSE.md."
    )
    (release / "notes.md").write_text("\n".join(lines) + "\n")
    return state


def main() -> int:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    sub = ap.add_subparsers(dest="step", required=True)
    s = sub.add_parser("stage", help="one country's new build")
    s.add_argument("country")
    s.add_argument("--built", default="out")
    s.add_argument("--previous", default="prev")
    s.add_argument("--release", default="release")
    s.add_argument("--force", action="store_true")
    f = sub.add_parser(
        "finish", help="index.json and notes; carry the rest when complete"
    )
    f.add_argument("--current", default="cur")
    f.add_argument("--previous", default="prev")
    f.add_argument("--release", default="release")
    f.add_argument(
        "--countries", required=True, help="every wanted country, space separated"
    )
    f.add_argument("--complete", action="store_true")
    args = ap.parse_args()

    if args.step == "stage":
        result = stage(
            args.country.lower(),
            pathlib.Path(args.built),
            pathlib.Path(args.previous),
            pathlib.Path(args.release),
            args.force,
        )
        return 1 if result == "refused" else 0
    state = finish(
        pathlib.Path(args.current),
        pathlib.Path(args.previous),
        pathlib.Path(args.release),
        args.countries.lower().split(),
        args.complete,
    )
    counts = {
        s: sum(1 for x in state.values() if x == s) for s in sorted(set(state.values()))
    }
    print(f"{'complete' if args.complete else 'in progress'}: {counts}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
