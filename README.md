# wiki-places

Places worth visiting in every country (mosques, temples, forts, waterfalls, national parks, beaches and more), built once a month from
Wikipedia and Wikidata and published as free JSON files. Every place has an English name, coordinates, its district and division, a
popularity mark, the lead text of its Wikipedia page with the credit that text needs, and a link to its lead photo.

Wikipedia's own search caps each category and leaves out pages without coordinates; this reads whole categories, both English Wikipedia
and the country's own languages (Bangla for Bangladesh, Nepali for Nepal), fills coordinates from Wikidata, keeps only places in the
country, and drops pages that are not places to visit.

## Get the data

Every month's files are a [GitHub Release](../../releases) of this repository. The latest one:

```
https://github.com/sayedshaun/wiki-places/releases/latest/download/bd-places.json
https://github.com/sayedshaun/wiki-places/releases/latest/download/bd-place_images.json
https://github.com/sayedshaun/wiki-places/releases/latest/download/bd-version.json
https://github.com/sayedshaun/wiki-places/releases/latest/download/index.json        every country in the release
```

Each month has its own release, `snapshot-YYYY-MM`. While it is built it is a pre-release that fills up country by country, and the
previous month's stays the latest; when it is done it becomes the latest. The latest release always holds every country: one whose
build failed that month, or whose new build had far fewer places than the last (a sign that something broke), keeps the previous
month's files, and the release notes say so.

Download them for your own use or your build. An app with many users should not send every phone to GitHub: put a small cache in front
(any caching proxy or CDN that fetches `releases/latest/download/<file>`) or copy the files to your own server. Licence: **CC BY-SA 4.0**, see [DATA_LICENSE.md](DATA_LICENSE.md).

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
  "sources": [{"title": "Wikipedia", "url": "https://en.wikipedia.org/?curid=51940532"}],
  "wikipedia": "en:Sajek Valley",
  "wikidata": "Q27925937",
  "summary": "Sajek Valley (Bengali: সাজেক উপত্যকা) is a popular tourist spot in Bangladesh, …",
  "summary_lang": "en",
  "text_source": {"title": "Sajek Valley", "url": "https://en.wikipedia.org/?curid=51940532",
                  "license": "CC BY-SA 4.0", "license_url": "https://creativecommons.org/licenses/by-sa/4.0/"}
}
```

| Field | Meaning |
|---|---|
| `id` | `wp-<page id>` for an English Wikipedia page; `<lang>wp-<page id>` (`bnwp-1162292`) for a page only the country's own Wikipedia has. Stable while the page lives. |
| `name`, `description` | English. A local-only page's English name and description come from Wikidata. |
| `district`, `division` | Slugs of the country's second and first administrative levels (geoBoundaries, or the outlines in `areas/<cc>/`). Districts that share a name end in their division's slug (`sao-sebastiao-sao-paulo`). |
| `coordinate_source` | `wikipedia`, `wikidata`, or `fixed` (by `fixes/<cc>.json`). |
| `category` | One of the categories in `config/place_types.json` (`religious`, `historical`, `nature`, `hills`, `waterfall`, `beach`, …). |
| `popularity` | 2 to 5, ranked within the country (top 2.5% get 5): by how many Wikipedias have a page on the place, then by how much its English page is read. |
| `summary`, `summary_lang` | The page's lead section as plain text, in English when there is an English page, else the local language. Empty when there is none. |
| `text_source` | **Show it wherever you show the summary**: the page, its link and its licence. |

### `<cc>-place_images.json`: each place's lead photo, by place id

```json
{"wp-51940532": {"url": "https://upload.wikimedia.org/…/500px-….jpg", "url_large": "https://upload.wikimedia.org/…/960px-….jpg",
                 "page": "https://commons.wikimedia.org/wiki/File:….jpg", "author": "…", "license": "CC BY-SA 4.0", "license_url": "…"}}
```

No photo is copied: these are links to Wikimedia's image servers. Only free files from Commons are kept; show `author` and `license`
with the photo.

### `<cc>-version.json`

When it was built, how many places and photos, how many came from each language and where the coordinates came from, and the credits.

## How it compares

Other open sources of places, and why this project exists alongside them (check each project's current terms before you rely on it):

| | Wikivoyage listings | OpenTripMap | Overture Maps Places / Foursquare OS Places | OpenStreetMap | wiki-places |
|---|---|---|---|---|---|
| Sights only, not shops and cafés | mostly | yes | no: mostly businesses | mixed | yes |
| A description to show | short, uneven | no | no | no | the Wikipedia lead paragraph, with its credit |
| Places only the country's own Wikipedia has | no | no | no | partly | yes, with English names from Wikidata |
| Popularity, to sort what matters | no | partly | no | no | yes, from Wikipedia coverage and page views |
| District and division of each place | no | no | no | no | yes (geoBoundaries) |
| Open files, commercial use, no API key | yes (CC BY-SA) | no: a hosted API | yes (CDLA-Permissive-2.0 / Apache-2.0) | yes (ODbL, share-alike database) | yes (CC BY-SA) |

They are good sources for other things: OpenStreetMap and Overture for small spots Wikipedia has no page about (viewpoints, local
parks), Wikivoyage for travellers' tips. They may become extra sources here later.

## How it is built

```
.github/workflows/monthly.yml   daily: builds what this month's release still lacks (two countries at a time), so it resumes after any stop
scripts/build_places.py         builds one country, several, or all into out/<cc>/
scripts/wiki.py                 polite Wikipedia / Wikidata / Commons access (see Polite to Wikimedia)
scripts/assemble.py             pages → places: in the country? a place to visit? duplicates, coordinates, popularity (pure, tested)
scripts/areas.py, geo.py        districts and divisions: areas/<cc>/ when present, else geoBoundaries
scripts/make_countries.py       writes countries/generated.json from Wikidata: ISO codes and the Wikipedias of official languages
scripts/publish.py              adds each built country to the month's release; finishes the month (index.json, last month's files for the rest)
config/countries.json           every country: code, its name as Wikipedia's categories write it, whether it has administrative areas
config/place_types.json         the categories read in every country ("Mosques in {country}" → religious) and words that mark a non-place
config/filters.json             more words that mark a non-place, matched as whole words
countries/default.json          extra categories and how deep each is read, for every country
countries/generated.json        generated by make_countries.py; never edited by hand
countries/<cc>.json             one country's own settings over the two above
fixes/<cc>.json                 corrections: hide, rename, move, each with a note
areas/<cc>/                     a country's own district outlines when geoBoundaries' are not the ones wanted (Bangladesh)
tests/                          unit tests, no network
```

**The data is never committed.** Git keeps every version of every file forever, so monthly data would make the repository grow without
end; each month's files go into a Release instead (up to 2 GB a file, not counted in the repository's size). The repository holds
only code and settings, a few MB. GitHub Actions is free and unlimited for public repositories, so the whole world can be rebuilt each
month at no cost.

### Run it yourself

Python 3.11 or newer, standard library only.

```
export WIKI_PLACES_CONTACT=you@example.com      # Wikimedia asks every bot for a contact (sent in the User-Agent)
python3 -I -m unittest discover -s tests
python3 -I scripts/build_places.py bd --expect "Sajek Valley,Chimbuk hill"
python3 -I scripts/build_places.py all --skip-days 20   # every country: a day or more; run again to carry on
```

### Settings of the monthly run (repository Settings → Secrets and variables → Actions)

| Name | Kind | What |
|---|---|---|
| `COUNTRIES` | variable | Countries to build, space separated, or `all` (the default) |
| `WIKI_PLACES_CONTACT` | variable | Contact sent to Wikimedia; the repository's URL when unset |

No secrets are needed. The run starts every day at 03:00 UTC and builds only what the month's release does not hold yet: on the
1st that is every country, on other days what is left. Each country goes into the release as soon as it is built, so a run that stops
(a time limit, a cancelled run, a Wikimedia outage) loses nothing and the next run carries on. The month is finished when every
country is in, or on the 10th at the latest, when the rest keep last month's files. A country whose new build has under 80% of last
month's places is not added, and its job fails, so GitHub sends you an e-mail. A run started by hand can name countries to build again.

GitHub pauses scheduled workflows in a public repository after 60 days without a commit; it e-mails first, and one click (or a
commit) turns them back on.

### Polite to Wikimedia

The build follows Wikimedia's [API etiquette](https://www.mediawiki.org/wiki/API:Etiquette) and [User-Agent policy](https://meta.wikimedia.org/wiki/User-Agent_policy):

- one request at a time in each country's build, at most two countries at once, with a short pause before each request;
- a User-Agent that names the project and how to reach it (`WIKI_PLACES_CONTACT`, else this repository's address);
- gzip-compressed answers, and batches of 50 pages or items per request;
- `maxlag=5`: while Wikimedia's servers are behind, the build waits as long as they ask. Only when a replica has stayed a little behind
  for ten minutes (Wikidata's, seen from some data centres, can for hours) does it accept up to 30 seconds for an hour;
- on "too many requests" or a server error it waits (`Retry-After` when given) and slows down; it gives up on a country after two hours.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md): most help is a fix or a category for one country, no code needed.

## Credits

Wikipedia and Wikimedia Commons contributors (CC BY-SA 4.0 and each photo's own licence), Wikidata (CC0), geoBoundaries
(www.geoboundaries.org, CC BY 4.0). Not affiliated with the Wikimedia Foundation.
