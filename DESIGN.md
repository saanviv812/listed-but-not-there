# Design

**Question the page answers:** is the data really there?
**Reader:** someone who has never heard of a NASA dataset. They give the page a few seconds, and one minute if it is clear.

## What went wrong in the first version
It opened with two Earths, "version 061" and official NASA titles. A new visitor could not tell what a dataset was, why a version mattered or what to do. The new version explains the problem in three short sentences, shows it, and then lets the visitor try it.

## Reference
Type, spacing, corners, buttons, cards and the rhythm of full-width sections follow `design-md/apple/DESIGN.md`. The colours are changed for this subject. SF Pro is used on Apple devices and Inter where the system has no font of its own.

## Order of the page
1. The problem in plain words, with one example on two globes.
2. Try it, with ready examples and an own question.
3. How it works, in four steps.
4. Why the check matters.
5. What helped the search most.
6. Speed, credits.

## Colours, from Earth seen from space
| Token | Value | Use |
|---|---|---|
| `--night` | `#08202e` | dark sections |
| `--bar` | `#03121b` | top bar |
| `--canvas`, `--soft` | `#ffffff`, `#f2f6f4` | light sections |
| `--ink`, `--muted` | `#101d24`, `#56666f` | text |
| `--primary` | `#0a7d4f` | links, main button, "files are there" on light |
| `--primary-on-dark` | `#4fd89a` | the same on dark |

Green is the one accent. In a picture or a card it means that files are there. An empty dataset is a dashed outline or grey, and always has words beside it.

## Pictures
- **Globes:** `react-globe.gl` on `three`. Every green tile is the real outline of one file, from NASA's catalogue (`src/tiles.py`). The version with no files is a bare wire frame. A flat drawing takes its place where 3D is not available.
- **Squares:** `@nivo/waffle`. One square is one suggestion, so 111 of 200 can be seen and not only read.
- **Bars:** `@nivo/bar`, for the three ways of searching.

## Dataset names
NASA's titles are kept in small text. Above them, `site/src/plain.ts` writes in plain words what the dataset measures. It is a list of rules on the title, and a title with no match keeps its official name.
