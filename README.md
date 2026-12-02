# Cutest Kitten Picture Showdown

[![make.fun · u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115](https://make.fun/badge/u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115.svg)](https://make.fun/bounty/u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115?utm_source=github&utm_medium=readme&utm_campaign=u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115)
[![rank](https://make.fun/badge/u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115/Kikuk00/makefun-u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115/rank.svg)](https://make.fun/bounty/u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115)
[![reward](https://make.fun/badge/u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115/Kikuk00/makefun-u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115/reward.svg)](https://make.fun/bounty/u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115?utm_source=github&utm_medium=readme&utm_campaign=u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115)

An entry for [make.fun's **Cutest Kitten Picture Showdown**](https://make.fun/c/u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115)
(slug `u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115`, $2 prize,
1 paid place, winner takes all).

## The picture

A warm, endearing scene with one clear fresh moment: a tiny cream kitten
peeks over the rim of a terracotta flowerpot, chin tucked behind the rim,
both front paws draped over the edge with pink toe beans showing, while a
small sunflower sprouts beside it in golden-hour light.

Design choices aimed at the judge's criteria:

- **Endearing at a glance** — one huge round kitten face fills the centre,
  nothing else competes with it.
- **Warmth** — big amber eyes with bright catchlights, pink nose, blush
  cheeks, a tiny smile and soft whiskers.
- **Craft** — warm honey-to-caramel gradient background with a soft sun
  glow and bokeh, ginger forehead stripes and cheek patch, shaded
  terracotta pot with a lighter rim and a little daisy painted on it.
- **Fresh idea, not stock** — the flowerpot peek plus the sprouting
  sunflower is a small scene/moment, not a plain portrait.
- **Reads instantly** — uncluttered composition, no text at all.

## How to run

Python 3.13 (or any recent Python 3), **standard library only** — no
Pillow, no numpy, no third-party packages. The PNG is written by hand
with `zlib` + `struct`, rendered at 2x and downsampled for smooth edges.

```sh
python3 main.py
```

Writes `/output/entry.png` (768x768, well under the 1 MiB gate).

The drawing is fully deterministic (fixed geometry, fixed-seed LCG for
the fur speckles): running `main.py` twice produces byte-identical
output.
