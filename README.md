# Draw the Cutest Puppy

[![make.fun · u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8](https://make.fun/badge/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8.svg)](https://make.fun/competitions/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8)
[![rank](https://make.fun/badge/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8/nguyenhuong74/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8/rank.svg)](https://make.fun/competitions/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8)
[![reward](https://make.fun/badge/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8/nguyenhuong74/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8/reward.svg)](https://make.fun/competitions/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8)

A golden puppy with floppy ears, huge glossy eyes, pink blush, a tongue
lolling out, a bow on one ear and a heart tag on its collar — drawn
entirely with code, no external assets and no network.

`main.py` uses only the Python standard library. It paints the scene on a
2048×2048 supersampled canvas with hand-written scanline shapes (ellipses,
rotated ellipses, capsules, polygons, hearts, sparkles and paw prints),
box-downscales to 1024×1024 for smooth anti-aliased edges, and encodes the
PNG by hand with `zlib` + `struct`. The output is fully deterministic and
well under the 1 MiB gate.

## Run it

```sh
python3 main.py
```

This writes `/output/entry.png` (or `$OUTPUT_DIR/entry.png` when the
`OUTPUT_DIR` environment variable is set), creating the directory if
needed.
