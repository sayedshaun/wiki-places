<div align="center">

# 🗺️ wiki-places

**Places worth visiting in every country, from Wikipedia and Wikidata, as free JSON files. Rebuilt every month.**

Temples, mosques and churches · forts, palaces and museums · national parks, waterfalls, lakes and beaches · and more

[![Monthly build](https://github.com/sayedshaun/wiki-places/actions/workflows/monthly.yml/badge.svg)](https://github.com/sayedshaun/wiki-places/actions/workflows/monthly.yml)
[![Latest release](https://img.shields.io/github/v/release/sayedshaun/wiki-places?label=snapshot&color=0a7d6f)](https://github.com/sayedshaun/wiki-places/releases/latest)
[![Code: MIT](https://img.shields.io/badge/code-MIT-blue)](LICENSE)
[![Data: CC BY-SA 4.0](https://img.shields.io/badge/data-CC%20BY--SA%204.0-orange)](DATA_LICENSE.md)
![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-3776ab)
![No dependencies](https://img.shields.io/badge/dependencies-none-brightgreen)

[**Get the data**](#-get-the-data) · [**Data format**](#-data-format) · [**How it compares**](#-how-it-compares) · [**How it works**](#-how-it-works) · [**Contributing**](#-contributing)

</div>

---

## ✨ What you get

For **227 countries and territories**, one file of places each, where every place has:

| | |
|---|---|
| 📍 **Where** | Coordinates, plus its **district and division** (the country's own administrative areas) |
| 🏷️ **What** | An English name, a short description and a category: `religious`, `historical`, `nature`, `waterfall`, `beach`, … |
| 📖 **About** | The lead section of its Wikipedia page, with the credit that text needs |
| 🖼️ **Photo** | A link to its lead photo on Wikimedia Commons, with author and licence |
| ⭐ **Popularity** | 2 to 5, ranked within the country, so you can show what matters first |

**Why not just query Wikipedia?** Its search caps each category and skips pages without coordinates. wiki-places reads **whole
categories** in English *and* the country's own languages (Bangla for Bangladesh, Japanese for Japan, …). It fills missing
coordinates from Wikidata, keeps only places inside the country, and drops pages that aren't places to visit. You get the result as
one file, with nothing to set up and no API key.

---

## 📦 Get the data

Every month is a [GitHub Release](https://github.com/sayedshaun/wiki-places/releases). Use `latest` to always get the newest
complete one:

```
https://github.com/sayedshaun/wiki-places/releases/latest/download/index.json            every country in the release
https://github.com/sayedshaun/wiki-places/releases/latest/download/<cc>-version.json     when a country was built
https://github.com/sayedshaun/wiki-places/releases/latest/download/<cc>-places.json      its places
https://github.com/sayedshaun/wiki-places/releases/latest/download/<cc>-place_images.json their photos
```

`<cc>` is the two-letter country code in lower case: `bd`, `jp`, `fr`, `us`, …

<table>
<tr><th>Shell</th><th>Python</th></tr>
<tr><td>

```bash
# one country
gh release download -R sayedshaun/wiki-places \
  --pattern 'jp-*'

# or with curl
curl -LO https://github.com/sayedshaun/wiki-places/\
releases/latest/download/jp-places.json
```

</td><td>

```python
import json, urllib.request

URL = ("https://github.com/sayedshaun/wiki-places"
       "/releases/latest/download/{}-places.json")

places = json.load(urllib.request.urlopen(URL.format("jp")))
top = [p["name"] for p in places if p["popularity"] == 5]
```

</td></tr>
</table>

> [!TIP]
> **Building an app?** Don't send every phone to GitHub. Put a small cache in front, such as any CDN or caching proxy that fetches
> `releases/latest/download/<file>`, or copy the files to your own server. Check `<cc>-version.json` and download the big files again
> only when its `built` date changes.

### How releases work

```mermaid
flowchart LR
    A["📅 1st of the month<br/>snapshot-YYYY-MM<br/>(pre-release)"] --> B["🔨 Countries added<br/>as each one finishes"]
    B --> C{"Every country in,<br/>or the 10th?"}
    C -- no --> B
    C -- yes --> D["✅ Becomes the latest release"]
```

- **The latest release always holds every country.** If a country's build fails one month, or comes out with far fewer places than
  last time (a sign that something broke), it keeps the previous month's files, and the release notes say so.
- **Older months stay downloadable**, one release per month.

---

## 📄 Data format

### `<cc>-places.json`: a list of places

```json
{
  "id": "wp-51940532",
  "slug": "sajek-valley",
  "name": "Sajek Valley",
  "district": "rangamati",
  "division": "chattogram",
  "latitude": 23.3857,
  "longitude": 92.292,
  "coordinate_source": "fixed",
  "category": "hills",
  "categories": ["hills"],
  "description": "Tourist spot in Bangladesh",
  "popularity": 4,
  "tags": ["Hill stations"],
  "sources": [{ "title": "Wikipedia", "url": "https://en.wikipedia.org/?curid=51940532" }],
  "wikipedia": "en:Sajek Valley",
  "wikidata": "Q27925937",
  "summary": "Sajek Valley (Bengali: সাজেক উপত্যকা) is a popular tourist spot in Bangladesh, …",
  "summary_lang": "en",
  "text_source": {
    "title": "Sajek Valley",
    "url": "https://en.wikipedia.org/?curid=51940532",
    "license": "CC BY-SA 4.0",
    "license_url": "https://creativecommons.org/licenses/by-sa/4.0/"
  }
}
```

<details>
<summary><b>What each field means</b></summary>

| Field | Meaning |
|---|---|
| `id` | `wp-<page id>` for an English Wikipedia page; `<lang>wp-<page id>` (`bnwp-1162292`) for a page only the country's own Wikipedia has. Stable while the page lives. |
| `name`, `description` | English. A local-only page's English name and description come from Wikidata. |
| `district`, `division` | Slugs of the country's second and first administrative levels (geoBoundaries, or the outlines in `areas/<cc>/`). Districts that share a name end in their division's slug (`sao-sebastiao-sao-paulo`). |
| `coordinate_source` | `wikipedia`, `wikidata`, or `fixed` (by `fixes/<cc>.json`). |
| `category` | One of the categories in `config/place_types.json`: `religious`, `historical`, `nature`, `hills`, `waterfall`, `beach`, … |
| `popularity` | 2 to 5, ranked within the country (top 2.5% get 5): by how many Wikipedias have a page on the place, then by how much its English page is read. |
| `summary`, `summary_lang` | The page's lead section as plain text: in English when there is an English page, else in the local language. Empty when there is none. |
| `text_source` | The page, its link and its licence. **Show it wherever you show the summary.** |

</details>

### `<cc>-place_images.json`: each place's lead photo, by place id

```json
{
  "wp-51940532": {
    "url": "https://upload.wikimedia.org/…/500px-….jpg",
    "url_large": "https://upload.wikimedia.org/…/960px-….jpg",
    "page": "https://commons.wikimedia.org/wiki/File:….jpg",
    "author": "…",
    "license": "CC BY-SA 4.0",
    "license_url": "…"
  }
}
```

No photo is copied: these are links to Wikimedia's image servers, and only free files from Commons are kept. Show `author` and
`license` with the photo.

### `<cc>-version.json`

When the country was built, how many places and photos it has, how many came from each language, where the coordinates came from,
and the credits.

---

## ⚖️ How it compares

Other open sources of places, and why this project exists alongside them. Check each project's current terms before you rely on it.

| | Wikivoyage listings | OpenTripMap | Overture / Foursquare OS Places | OpenStreetMap | **wiki-places** |
|---|:---:|:---:|:---:|:---:|:---:|
| Sights only, not shops and cafés | mostly | ✅ | ❌ mostly businesses | mixed | ✅ |
| A description to show | short, uneven | ❌ | ❌ | ❌ | ✅ Wikipedia lead, with credit |
| Places only the local Wikipedia has | ❌ | ❌ | ❌ | partly | ✅ with English names |
| Popularity, to sort what matters | ❌ | partly | ❌ | ❌ | ✅ |
| District and division of each place | ❌ | ❌ | ❌ | ❌ | ✅ |
| Open files, commercial use, no API key | ✅ CC BY-SA | ❌ hosted API | ✅ CDLA / Apache-2.0 | ✅ ODbL (share-alike) | ✅ CC BY-SA |

Each is good at something else: **OpenStreetMap** and **Overture** for small spots Wikipedia has no page about (viewpoints, local
parks), and **Wikivoyage** for travellers' tips. They may become extra sources here later.

---

## ⚙️ How it works

```mermaid
flowchart LR
    subgraph Wikimedia
      WP["Wikipedia<br/>English + local languages"]
      WD["Wikidata<br/>names, coordinates, links"]
      CM["Commons<br/>photos and credits"]
    end
    GB["geoBoundaries<br/>districts"]
    WP & WD & CM & GB --> B["build_places.py<br/>one country"]
    B --> F["filter: in the country?<br/>a place to visit?<br/>duplicates?"]
    F --> R["rank and cap<br/>(popularity)"]
    R --> P["publish.py<br/>→ this month's release"]
```

A GitHub Actions workflow runs **every day at 03:00 UTC**. It builds only what this month's release doesn't hold yet: every country
on the 1st, and only what's left on the other days. Two countries build at a time, and each goes into the release as soon as it
finishes. A run that stops (a time limit, a cancelled run, a Wikimedia outage) loses nothing, and the next run carries on.

**The data is never committed.** Git keeps every version of every file forever, so monthly data would make the repository grow
without end. Releases hold files up to 2 GB each without counting toward the repository's size. The repository holds only code and
settings, and GitHub Actions is free for public repositories, so rebuilding the whole world each month costs nothing.

### 🤝 Polite to Wikimedia

The build follows Wikimedia's [API etiquette](https://www.mediawiki.org/wiki/API:Etiquette) and
[User-Agent policy](https://meta.wikimedia.org/wiki/User-Agent_policy):

- **One request at a time** per country, at most two countries at once, with a short pause before each request.
- **An honest User-Agent** that names the project and how to reach it (`WIKI_PLACES_CONTACT`, else this repository's address).
- **Compressed answers** (gzip), and batches of 50 pages or items per request.
- **`maxlag=5`:** while Wikimedia's servers are behind, the build waits as long as they ask. Only when a replica has stayed a little
  behind for two minutes (Wikidata's can for hours, seen from some data centres) does it accept up to 30 seconds of lag, for an hour.
- **Backs off** on "too many requests" or a server error, using `Retry-After` when given, and gives up on a country after two hours.

<details>
<summary><b>📁 Repository layout</b></summary>

```
.github/workflows/monthly.yml   daily: builds what this month's release still lacks, two countries at a time
scripts/build_places.py         builds one country, several, or all into out/<cc>/
scripts/wiki.py                 polite Wikipedia / Wikidata / Commons access
scripts/assemble.py             pages → places: in the country? a place to visit? duplicates, coordinates, popularity (pure, tested)
scripts/areas.py, geo.py        districts and divisions: areas/<cc>/ when present, else geoBoundaries
scripts/make_countries.py       writes countries/generated.json from Wikidata: ISO codes and the Wikipedias of official languages
scripts/publish.py              adds each built country to the month's release; finishes the month (index.json, last month's files for the rest)
config/countries.json           every country: code, its name as Wikipedia's categories write it, whether it has administrative areas
config/place_types.json         the categories read in every country ("Mosques in {country}" → religious), caps, and words that mark a non-place
config/filters.json             more words that mark a non-place, matched as whole words
countries/default.json          extra categories and how deep each is read, for every country
countries/generated.json        generated by make_countries.py; never edited by hand
countries/<cc>.json             one country's own settings over the two above
fixes/<cc>.json                 corrections: hide, rename, move, each with a note
areas/<cc>/                     a country's own district outlines when geoBoundaries' are not the ones wanted (Bangladesh)
tests/                          unit tests, no network
Makefile                        shortcuts: make test, lint, format, check, build
.pre-commit-config.yaml         checks on every commit: ruff (88 columns, ruff.toml), file checks, unit tests
```

</details>

<details>
<summary><b>🛠️ Run it yourself</b></summary>

Python 3.11 or newer, standard library only. `make` lists the shortcuts.

```bash
export WIKI_PLACES_CONTACT=you@example.com   # Wikimedia asks every bot for a contact
make setup                                   # once: turn on the pre-commit hooks
make test                                    # unit tests, no network
make lint                                    # ruff, 88 columns (make format fixes)
make build CC="bd np"                        # one or more countries into out/
make build-all                               # every country: a day or more; run again to carry on
```

Every commit runs ruff (lint and format), basic file checks and the unit tests through
[pre-commit](https://pre-commit.com); `make check` runs them all on every file.

</details>

<details>
<summary><b>🔧 Running it in your own fork</b></summary>

No secrets are needed. Optional settings, under **Settings → Secrets and variables → Actions → Variables**:

| Name | What |
|---|---|
| `COUNTRIES` | Countries to build, space separated, or `all` (the default) |
| `WIKI_PLACES_CONTACT` | Contact sent to Wikimedia; the repository's address when unset |

- **Start a build by hand:** go to **Actions → Monthly build → Run workflow**, and optionally name countries to build again.
- **Finishing the month:** the month is finished when every country is in, or on the 10th at the latest. Any country still missing
  then keeps last month's files.
- **Safety check:** if a country's new build has under 80% of last month's places, it isn't added. Its job fails, so GitHub e-mails
  you.
- **Inactive repositories:** GitHub pauses scheduled workflows in a public repository after 60 days without a commit. It e-mails
  first, and one click (or a commit) turns them back on.

</details>

---

## 🙌 Contributing

Most help needs no code: a fix or a missing category for one country. See [CONTRIBUTING.md](CONTRIBUTING.md).

## 📜 Licence and credits

- **Code:** [MIT](LICENSE).
- **Data:** [CC BY-SA 4.0](DATA_LICENSE.md).

Built from the work of **Wikipedia** and **Wikimedia Commons** contributors (CC BY-SA 4.0, and each photo's own licence),
**Wikidata** (CC0) and **[geoBoundaries](https://www.geoboundaries.org)** (CC BY 4.0).

<sub>Not affiliated with the Wikimedia Foundation.</sub>
