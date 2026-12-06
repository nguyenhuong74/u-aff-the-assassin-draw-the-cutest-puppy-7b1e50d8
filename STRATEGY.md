# Strategy

The judge picks the cuter puppy at first glance, so the design maximises
immediate "aww" factor: an oversized head filling the frame, huge glossy
eyes with double highlights and tiny lashes, long floppy ears, a small
shiny nose, a pink tongue lolling out, layered blush, a bow on one ear and
a heart tag on a pink collar. A warm peach gradient with a soft halo, faint
paw prints, hearts and sparkles keeps the background cosy without competing
with the puppy. A tan eye patch and cream forehead blaze give the pup a
distinctive, memorable face rather than a generic one.

Technically, everything is drawn with original code using only the Python
standard library: scanline ellipses, rotated ellipses, capsules and
polygons on a 2048×2048 supersampled canvas, box-downscaled to 1024×1024
for anti-aliasing, then encoded as a PNG by hand with zlib + struct. The
result is deterministic, network-free and far under the 1 MiB gate.
