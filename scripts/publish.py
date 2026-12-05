#!/usr/bin/env python3
"""
Puts together the files of a new release from this run's builds (out/<cc>/) and the previous release's files (prev/), so the latest
release always holds every country, even one that failed this month or was not rebuilt:

  <cc>-places.json, <cc>-place_images.json, <cc>-version.json   one set per country
  index.json                                                    every country in the release: when built, how many places and photos
  notes.md                                                      the release's description

A country whose new build holds under 80% of the places of the previous release's (a busy day at Wikipedia, a category renamed) keeps
the previous files, and the script ends with exit code 1 once everything is written, so the run is marked failed and its owner gets an
e-mail; --force takes the new build anyway.

  python3 -I scripts/publish.py --built out --previous prev --release release
"""

import argparse
import datetime
import json
import pathlib
import shutil
import sys

MIN_SHARE = 0.8
FORMAT = 1
KINDS = ("places", "place_images")


def names(cc: str) -> dict:
    """The release's file names of one country."""
    return {kind: f"{cc}-{kind}.json" for kind in KINDS}


def take_build(cc: str, built: pathlib.Path, release: pathlib.Path) -> dict:
    """Copies one country's new build into the release under the release's names; its version.json names those files."""
    version = json.loads((built / "version.json").read_text())
    for kind, name in names(cc).items():
        shutil.copy(built / version["files"][kind], release / name)
    version["files"] = names(cc)
    (release / f"{cc}-version.json").write_text(
        json.dumps(version, ensure_ascii=False, indent=1) + "\n"
    )
    return version


def take_previous(cc: str, prev: pathlib.Path, release: pathlib.Path) -> dict:
    for name in [*names(cc).values(), f"{cc}-version.json"]:
        shutil.copy(prev / name, release / name)
    return json.loads((prev / f"{cc}-version.json").read_text())


def publish(
    built: pathlib.Path, prev: pathlib.Path, release: pathlib.Path, force: bool = False
) -> dict[str, str]:
    """Writes the release folder; returns each country's fate: 'new', 'first', 'kept' (refused, previous kept) or 'carried'."""
    release.mkdir(parents=True, exist_ok=True)
    fate: dict[str, str] = {}
    versions: dict[str, dict] = {}
    for d in sorted(p for p in built.iterdir() if p.is_dir() and len(p.name) == 2):
        if not (d / "version.json").exists():
            continue
        cc = d.name
        new = json.loads((d / "version.json").read_text())
        if new.get("partial"):
            print(f"{cc}: a partial build (--only or --no-local): left out")
            continue
        old_file = prev / f"{cc}-version.json"
        old = json.loads(old_file.read_text()) if old_file.exists() else None
        if (
            old
            and new["places"] < old["places"] * MIN_SHARE
            and not force
            and all((prev / n).exists() for n in names(cc).values())
        ):
            print(
                f"{cc}: refused: {new['places']} places, under {MIN_SHARE:.0%} of the previous {old['places']}; the previous files stay"
            )
            versions[cc], fate[cc] = take_previous(cc, prev, release), "kept"
            continue
        versions[cc] = take_build(cc, d, release)
        fate[cc] = "new" if old else "first"
        if old:
            print(f"{cc}: {old['places']} → {new['places']} places")
        else:
            print(f"{cc}: first release, {new['places']} places")
    for f in sorted(prev.glob("??-version.json")) if prev.exists() else []:
        cc = f.name[:2]
        if cc not in fate and all((prev / n).exists() for n in names(cc).values()):
            versions[cc], fate[cc] = take_previous(cc, prev, release), "carried"

    index = {
        "format": FORMAT,
        "updated": datetime.datetime.now(datetime.timezone.utc).strftime(
            "%Y-%m-%dT%H:%M:%SZ"
        ),
        "countries": {
            cc: {"built": v["built"], "places": v["places"], "photos": v["photos"]}
            for cc, v in sorted(versions.items())
        },
    }
    (release / "index.json").write_text(
        json.dumps(index, ensure_ascii=False, indent=1) + "\n"
    )

    label = {
        "new": "rebuilt",
        "first": "first release",
        "kept": "**refused** (too few places): previous kept",
        "carried": "not rebuilt: previous kept",
    }
    rows = [
        f"| {v['country']} | {v['places']} | {v['photos']} | {v['built']} | {label[fate[cc]]} |"
        for cc, v in sorted(versions.items())
    ]
    (release / "notes.md").write_text(
        "\n".join(
            [
                (
                    "Places from Wikipedia and Wikidata, one set of files per country: `<cc>-places.json`, `<cc>-place_images.json`, "
                    "`<cc>-version.json`; `index.json` lists them."
                ),
                "",
                "| Country | Places | Photos | Built | This month |",
                "|---|---|---|---|---|",
                *rows,
                "",
                (
                    "Text: Wikipedia, CC BY-SA 4.0 (each place's `text_source`). Facts: Wikidata, CC0. Areas: geoBoundaries, CC BY 4.0. "
                    "Photos are links to Wikimedia Commons, each under its own licence. The data files are under CC BY-SA 4.0: see DATA_LICENSE.md."
                ),
            ]
        )
        + "\n"
    )
    return fate


def main() -> int:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument(
        "--built", default="out", help="this run's builds, one folder per country"
    )
    ap.add_argument(
        "--previous",
        default="prev",
        help="the previous release's files (may be missing)",
    )
    ap.add_argument("--release", default="release", help="where to write")
    ap.add_argument(
        "--force",
        action="store_true",
        help="take a new build even with far fewer places",
    )
    args = ap.parse_args()
    fate = publish(
        pathlib.Path(args.built),
        pathlib.Path(args.previous),
        pathlib.Path(args.release),
        args.force,
    )
    if not fate:
        print("nothing to publish")
        return 2
    counts = {
        f: sum(1 for x in fate.values() if x == f) for f in sorted(set(fate.values()))
    }
    print(f"release: {len(fate)} countries {counts}")
    return 1 if "kept" in fate.values() else 0


if __name__ == "__main__":
    sys.exit(main())
