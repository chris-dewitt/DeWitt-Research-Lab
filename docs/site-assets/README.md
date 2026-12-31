---
document_id: DRL-WEB-019
title: "Site Image Assets and Provenance"
version: 1.1.0
status: DRAFT
owner: Christopher Noxon DeWitt
last_updated: 2026-12-31
---

# Site image assets and provenance

Provenance record for the photographic imagery on dewitt-labs.com. Every image
is derived from a Library of Congress photograph that is in the public domain
or carries no known publication restrictions.

Nothing here is AI-generated. Each is a real archival photograph with a
reproducible treatment applied.

**The image files themselves are not tracked in this repository.** This
repository's public-source audit (`scripts/validate_public_repository.py`)
reads every tracked file as UTF-8 text in order to scan it for secrets and
other leaks, so a binary file cannot be checked and is rejected. That is a
deliberate control, not an oversight, and it is not worth weakening to store
five pictures. The rendered files are served from the site's own media hosting;
this document carries the record, including a checksum for each file so a copy
can be verified against what was published.

## Inventory

| File | Subject | LoC item | Rights, as stated by the Library |
|---|---|---|---|
| `spy-teletype.png` | A hand lifting the printout from a teletype machine, 1941 | [2017795414](https://www.loc.gov/item/2017795414/) | FSA/OWI: "in the public domain and are free to use and reuse" |
| `spy-keypunch.png` | Mrs. Elsie Maddox at an automatic key punch and tabulator, 1940 | [2017692402](https://www.loc.gov/item/2017692402/) | FSA/OWI: same public-domain statement |
| `spy-statedept.png` | State Department communications centre and teletype room, 1956 | [2017657507](https://www.loc.gov/item/2017657507/) | "No known restrictions on publication." |
| `spy-switchboard.png` | The town telephone switchboard, Oakridge, Oregon | FSA negative `8c24973` | FSA/OWI: same public-domain statement |
| `spy-patchpanel.png` | A worker at a telephone switchboard, Shasta Dam, California | FSA negative `8c23274` | FSA/OWI: same public-domain statement |

"FSA/OWI" is the Farm Security Administration / Office of War Information, the
US government photographic programme that ran from 1935 to 1944. Its negatives
were made as works of the federal government, which is why the Library states
them as public domain outright rather than as "no known restrictions".

Two further candidates were discarded during this work because their Library
records returned no rights statement at all. Unclear licensing is not used.

## Published files

Rendered at 620px wide, 4-colour PNG.

| File | Bytes | SHA-256 | Served at |
|---|---|---|---|
| `spy-teletype.png` | 39399 | `4c5802cccd27a54eb428f914e9a4d6b13b37ca4d19329b4dd64d6febb5a5f9c9` | `static.wixstatic.com/media/3a38f3_dc29309b3bbf4c5bbb2d406a91e18bb5~mv2.png` |
| `spy-keypunch.png` | 36012 | `27d3771f9132f7980e79e3ebf0694ffd1864821b5a7bb644d2e2dec624ae4617` | `static.wixstatic.com/media/3a38f3_49c83df982c54671b72e370b4119f30b~mv2.png` |
| `spy-statedept.png` | 37874 | `0b777bc546d347584e8ce833e705a4934d112a3ace362771952d05f36580a9e5` | `static.wixstatic.com/media/3a38f3_0455ad90f09d451ea0370be499fa42c6~mv2.png` |
| `spy-switchboard.png` | 57934 | `518cf5ab417ec447d850f7d8bc9f57cf3b4ee3b27bfeee79cf2716e21ebdb89d` | `static.wixstatic.com/media/3a38f3_fd6fa13567d44f7bbdfd0895ddf5d1c4~mv2.png` |
| `spy-patchpanel.png` | 43521 | `4f6708e18302ed2f31e843be932d6f3aaddf7b7dbda13c295f48039e7cfac9fb` | `static.wixstatic.com/media/3a38f3_0d6872ba85744f5d854d298b276884ba~mv2.png` |

Placement on the site: teletype on `history`, key punch on `security`, State
Department room on `politics`, switchboard on `policy`, patch panel on
`economy`. Each caption on the site carries the credit line the Library asks
for, "Library of Congress Prints and Photographs Division".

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
5. **Encoding** — 620px wide, quantised to a 4-colour palette, optimised PNG.
   The output is near two-tone, so a 4-colour palette is visually
   indistinguishable from full-quality WebP at roughly a third of the bytes
   (measured: 48 KB against 131 KB on a representative image).

Two source photographs that survived licensing review were still dropped after
rendering, because at inline size they read as dark mud with no legible subject.
Exposure tuning did not recover them; the compositions were the problem.

## Known limitations

- The images are 620px wide, so a 2x display upscales them and coarsens the
  halftone. This reads as a deliberate newsprint enlargement rather than a
  defect. Serving 2x assets would roughly triple the bytes.
- The two FSA negatives identified only by negative number are cited at
  collection level. They are covered by the same collection-wide public-domain
  statement, but there is no per-item URL to link.
