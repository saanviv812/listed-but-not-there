# Design

**Question the page answers:** does NASA have files for what I want to study, at this place, in this month?
**Visitor:** someone who needs satellite data for a place and a month, and may not know NASA's dataset names. In the first minute they should see one dataset with files, one without, and try a question of their own.

## What I looked at (30 December 2026)
| Page | What I noticed | Used here |
|---|---|---|
| NASA Earthdata Search | List on the left, map on the right, number of files in every row. It opens with a tour in front of a full filter panel | List beside a map, and the file count first in each row. No tour and no filters |
| Copernicus Browser | The map fills the screen, and a login box covers it at first | Large map. Nothing in front of it |
| Airtable, from the awesome-design-md notes | Calm layout around dense information | Few lines, much white space |

## Three layouts
A. Question on top, list on the left, map on the right. B. Two Earths on the first screen, search below. C. One row for each dataset and one box for each year.
A separate AI review, which did not know which one I liked, chose A. It states the job, shows files and no files in one view, and the map makes a file something one can see. B pushed the tool down, so its two Earths moved into the story. C needs a legend and does not fit a phone.

## The page
1. Name, title, one sentence, and the question box with place and month.
2. The answer. Rows with files, then rows that are listed but have no files. The chosen row is drawn on the map: every green shape is the real outline of a file. A dataset with no files makes the map pale and empty.
3. The story in steps. Words on the left, picture or table on the right.

It opens with a saved answer, with its date, because a live one takes a few seconds. Pressing Search asks NASA again.

A menu on the left lists the parts of the page and marks the one being read. On a tablet and a phone a button opens it.

On a phone the map comes first and stays at the top while the list scrolls, so tapping a row shows at once what changes.

## Colours and parts
Titles in Soft Joint Sans, other text in Google Sans Flex. White, greys and black, with leaf green (`#a8d672`, `#f2f8e9`, `#3f6d17`). Green always means that files are there. "No files" is in red words and never only a colour. Shared parts are in `site/src/shared.css`, and the parts of this page are in `site/src/styles.css`.

The mark is four tiles, three filled and one dashed: listed, but not there.

## Pictures and charts
- Map: NASA GIBS satellite picture, with outlines from NASA's catalogue, drawn in SVG (`PlaceMap.tsx`).
- Two Earths: `react-globe.gl`. Each tile is one real file (`src/tiles.py`).
- Bars: Nivo. Squares: a few lines of SVG, because the library ran its animation code for each of the 382 squares and blocked a slow phone for seconds.
- No hover box on either, because the values are already written. The charts and the globe load only when the reader comes near.

## Where I left a rule
- The place on the map is a dashed box and not the exact border, because the search itself uses a box.
