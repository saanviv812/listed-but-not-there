# Design

**Question the screen answers:** is the data really there?
**Reader:** someone who gives the page five seconds first, and one minute if it is clear.

## Directions tried
**A. The two Earths.** Both versions of one dataset claim the whole world. The one with files is a full Earth. The one without files is only an outline of the same size. A strip of years sits under each.

**B. The timeline board.** Many datasets as rows, years as columns, claimed years as outlines and years with files filled in. It carries more information, but a first-time reader has to learn the rows, the columns and the two marks before the idea is clear. It could also belong to any project planning tool.

**Choice: A.** The missing Earth is understood before reading. The strip of years from B is kept as the second layer, because most gaps are about time and not place.

## Taken from the reference
Read: `Product design/design-md/apple/DESIGN.md`, chosen by Saanvi.
- Full-width sections with no gap. The change from dark to light is the divider.
- One large object in each section, with empty space around it.
- Headings at weight 600 with slightly tight letters. Body text at 17px.
- One accent colour. No gradients, and no shadow on cards, buttons or text.
- Round-ended controls.

Not taken: its blue, its fonts, its near-black greys, its navigation, its photographs and its page layouts.

## Colour, from a satellite's view of Earth
| Token | Value | Use |
|---|---|---|
| `--ocean` | `#08263a` | dark sections |
| `--cloud` | `#f2f6f8` | light sections |
| `--white` | `#ffffff` | results, land on the full Earth |
| `--ink` | `#0d1c26` | text, main button |
| `--ink-2` | `#48606e` | second text on light |
| `--mist` | `#b4cbd8` | second text and outlines on dark |
| `--sea` | `#0a6f94` | files exist, on light |
| `--sea-bright` | `#58c3e6` | files exist, on dark |

Sea blue has one meaning everywhere: files exist. Buttons are ink, so the accent is never used for "click here". "Listed, but no files" is an empty dashed outline, always with words. It is not red, because a gap is not a fault.

## Type, corners, motion
- Urbanist for headings and counts, Figtree for text, figures of equal width.
- Controls have round ends, the year strips have 3px corners, sections have none.
- When a place or month changes, the counts fade in over 200 ms. With reduced motion they show at once.

## States
Checking, files, no files, not listed for this date, NASA did not answer (never shown as "no files"), very large counts, and a 360 px phone.
