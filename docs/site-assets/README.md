---
document_id: DRL-ASSET-001
version: 1.0
status: accepted
owner: Chris DeWitt
updated: 2026-12-31
---

# Site image assets and provenance

Images used on dewitt-labs.com. Every file here is derived from a Library of
Congress photograph that is in the public domain or carries no known
publication restrictions. The table records the source item so the claim can be
re-checked without trusting this file.

Nothing here is AI-generated. Each file is a real archival photograph with a
reproducible treatment applied (see "Treatment" below).

## Inventory

| File | Subject | LoC item | Collection | Rights as stated by LoC |
|---|---|---|---|---|
| `img/spy-teletype.png` | A hand lifting the printout from a teletype machine, 1941 | [2017795414](https://www.loc.gov/item/2017795414/) | FSA/OWI black-and-white negatives | "The contents of the Library of Congress Farm Security Administration/Office of War Information Black-and-White Negatives are in the public domain and are free to use and reuse." |
| `img/spy-keypunch.png` | An operator at an automatic key punch and tabulator, 1940 | [2017692402](https://www.loc.gov/item/2017692402/) | FSA/OWI black-and-white negatives | Same FSA/OWI public-domain statement |
| `img/spy-switchboard.png` | A town telephone switchboard, Oakridge, Oregon | [FSA 8c24973](https://www.loc.gov/collections/fsa-owi-black-and-white-negatives/) | FSA/OWI black-and-white negatives | Same FSA/OWI public-domain statement |
| `img/spy-patchpanel.png` | A worker at a telephone switchboard, Shasta Dam, California | [FSA 8c23274](https://www.loc.gov/collections/fsa-owi-black-and-white-negatives/) | FSA/OWI black-and-white negatives | Same FSA/OWI public-domain statement |
| `img/spy-statedept.png` | State Department communications centre and teletype room, 1956 | [2017657507](https://www.loc.gov/item/2017657507/) | U.S. News & World Report photograph collection | "No known restrictions on publication." |

"FSA/OWI" is the Farm Security Administration / Office of War Information, the
US government photographic programme that ran from 1935 to 1944. Its negatives
were made as works of the federal government, which is why the Library states
them as public domain outright rather than as "no known restrictions".

## Credit line

The Library asks that reproductions credit the holding division. Captions on the
site carry:

> Library of Congress Prints and Photographs Division

## Treatment

Each source JPEG was converted to greyscale and then:

1. **Border trim** — negative frames and mounts removed by scanning inward from
   each edge while the edge line's *median* luminance reads as frame (very dark)
   or mount (very light). The median is used rather than the variance because
   the handwritten catalogue numbers on the negatives are high-variance outliers
   and defeated a variance test.
2. **Tone curve** — autocontrast, then gamma 0.88 and a contrast factor of 1.45,
   with the black point lifted off zero so the result reads as ink on paper
   rather than as a backlit photograph.
3. **Dot screen** — a halftone lattice rotated 45 degrees, dot radius tracking
   local darkness, composited at 55% over the continuous-tone image. The dots
   are drawn on a rotated *lattice* sampled from the upright image rather than by
   rotating the image itself, which avoids resampling artefacts at the edges.
4. **Duotone** — mapped between the site's ink and paper colours.
5. **Encoding** — 620px wide, quantised to a 4-colour palette and saved as
   optimised PNG. The output is near two-tone, so a 4-colour palette is visually
   indistinguishable from full-quality WebP at roughly a third of the bytes
   (measured: 48 KB against 131 KB on a representative image).

These files are the ones uploaded to the site's media hosting. They are kept
here so the site's imagery has a provenance record in the repository rather than
existing only on a hosting provider.
