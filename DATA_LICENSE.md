# Licence of the data

The **code** in this repository is under the MIT licence (`LICENSE`). The **data files it builds** (the GitHub Releases: every
`<cc>.sqlite.gz` and `index.json`) are under
**[Creative Commons Attribution-ShareAlike 4.0](https://creativecommons.org/licenses/by-sa/4.0/)** (CC BY-SA 4.0), because they hold
text from Wikipedia, which is under that licence.

You may use them for anything, commercial use included, if you:

1. **Credit the sources.** Wherever you show a place's `summary`, show its text source (`text_source_title` and `text_source_url`:
   the Wikipedia page, with a link) and its licence (`text_license` in the `meta` table: CC BY-SA 4.0). Wherever you show a photo,
   show its `author` and `license` from the `photos` table.
2. **Share alike.** If you publish a changed or extended copy of the data itself, publish it under CC BY-SA 4.0 too. An app or a site
   that only shows the data does not have to open its own code.

Where the parts come from:

| Part | Source | Licence |
|---|---|---|
| Lead text (`summary`) | Wikipedia, in English or the country's own language | CC BY-SA 4.0 |
| Names, short descriptions, coordinates, page ids | Wikipedia and Wikidata | CC BY-SA 4.0 (Wikipedia), CC0 (Wikidata) |
| Districts and divisions (`district`, `division`), and the outlines in `areas/` | geoBoundaries (www.geoboundaries.org) | CC BY 4.0, each country's dataset under its own open licence |
| Photos | Wikimedia Commons: **links only**, no photo is copied | Each photo's own licence, in the `photos` table |
| Popularity | Wikipedia's page-view figures, ranked within each country | CC BY-SA 4.0 (as part of the data) |
