#!/usr/bin/env python3
"""Draw one very cute puppy, entirely with code (stdlib only).

The picture is painted on a 2048x2048 supersampled canvas with simple
scanline shapes (ellipses, rotated ellipses, capsules, polygons), then
box-downscaled to 1024x1024 for smooth anti-aliased edges and encoded
as a PNG by hand with zlib + struct. No network, no external assets,
fully deterministic.
"""

import math
import os
import struct
import zlib

SS = 2                 # supersampling factor
SIZE = 1024            # final image size
W = H = SIZE * SS      # canvas size


def C(hexstr):
    """'#rrggbb' -> (r, g, b) tuple."""
    h = hexstr.lstrip('#')
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


class Canvas:
    def __init__(self, w, h):
        self.w = w
        self.h = h
        self.px = bytearray(w * h * 3)

    def blend_span(self, y, x0, x1, color, alpha):
        """Alpha-blend a horizontal span on row y (canvas coords)."""
        if y < 0 or y >= self.h:
            return
        x0 = max(0, x0)
        x1 = min(self.w - 1, x1)
        if x1 < x0:
            return
        r, g, b = color
        base = (y * self.w + x0) * 3
        if alpha >= 0.999:
            row = bytes((r, g, b)) * (x1 - x0 + 1)
            self.px[base:base + len(row)] = row
            return
        ia = 1.0 - alpha
        px = self.px
        for i in range(base, base + (x1 - x0 + 1) * 3, 3):
            px[i] = int(r * alpha + px[i] * ia)
            px[i + 1] = int(g * alpha + px[i + 1] * ia)
            px[i + 2] = int(b * alpha + px[i + 2] * ia)

    def ellipse(self, cx, cy, rx, ry, color, alpha=1.0):
        """Filled axis-aligned ellipse (coords in final-image units)."""
        cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
        y0 = int(math.floor(cy - ry))
        y1 = int(math.ceil(cy + ry))
        for y in range(y0, y1 + 1):
            t = (y + 0.5 - cy) / ry
            if abs(t) >= 1.0:
                continue
            dx = rx * math.sqrt(1.0 - t * t)
            self.blend_span(y, int(math.floor(cx - dx)),
                            int(math.ceil(cx + dx)), color, alpha)

    def rot_ellipse(self, cx, cy, rx, ry, deg, color, alpha=1.0):
        """Filled rotated ellipse; deg rotates the rx axis."""
        cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
        th = math.radians(deg)
        ct, st = math.cos(th), math.sin(th)
        ext = math.sqrt((rx * ct) ** 2 + (ry * st) ** 2)
        exty = math.sqrt((rx * st) ** 2 + (ry * ct) ** 2)
        y0 = int(math.floor(cy - exty))
        y1 = int(math.ceil(cy + exty))
        for y in range(y0, y1 + 1):
            dy = y + 0.5 - cy
            # Solve ((dx*ct + dy*st)/rx)^2 + ((-dx*st + dy*ct)/ry)^2 = 1
            a = (ct / rx) ** 2 + (st / ry) ** 2
            bq = 2.0 * dy * st * ct * (1.0 / rx ** 2 - 1.0 / ry ** 2)
            cq = (dy * st / rx) ** 2 + (dy * ct / ry) ** 2 - 1.0
            disc = bq * bq - 4.0 * a * cq
            if disc < 0:
                continue
            root = math.sqrt(disc)
            xa = (-bq - root) / (2.0 * a)
            xb = (-bq + root) / (2.0 * a)
            self.blend_span(y, int(math.floor(cx + xa)),
                            int(math.ceil(cx + xb)), color, alpha)

    def capsule(self, x1, y1, x2, y2, radius, color, alpha=1.0):
        """Thick round-capped line segment."""
        x1, y1, x2, y2, radius = (v * SS for v in (x1, y1, x2, y2, radius))
        steps = max(2, int(math.hypot(x2 - x1, y2 - y1) / (radius * 0.35)))
        for i in range(steps + 1):
            t = i / steps
            cx = (x1 + (x2 - x1) * t) / SS
            cy = (y1 + (y2 - y1) * t) / SS
            self.ellipse(cx, cy, radius / SS, radius / SS, color, alpha)

    def polygon(self, pts, color, alpha=1.0):
        """Filled polygon, scanline even-odd (final-image coords)."""
        pts = [(x * SS, y * SS) for x, y in pts]
        ys = [p[1] for p in pts]
        y0 = int(math.floor(min(ys)))
        y1 = int(math.ceil(max(ys)))
        n = len(pts)
        for y in range(y0, y1 + 1):
            yc = y + 0.5
            nodes = []
            for i in range(n):
                xa, ya = pts[i]
                xb, yb = pts[(i + 1) % n]
                if (ya <= yc < yb) or (yb <= yc < ya):
                    nodes.append(xa + (yc - ya) / (yb - ya) * (xb - xa))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self.blend_span(y, int(math.floor(nodes[i])),
                                int(math.ceil(nodes[i + 1])), color, alpha)

    def heart(self, cx, cy, s, color, alpha=1.0):
        """A little heart: two lobes plus a downward triangle."""
        self.ellipse(cx - 0.42 * s, cy - 0.28 * s, 0.46 * s, 0.46 * s,
                     color, alpha)
        self.ellipse(cx + 0.42 * s, cy - 0.28 * s, 0.46 * s, 0.46 * s,
                     color, alpha)
        self.polygon([(cx - 0.82 * s, cy - 0.05 * s),
                      (cx + 0.82 * s, cy - 0.05 * s),
                      (cx, cy + 0.95 * s)], color, alpha)

    def sparkle(self, cx, cy, s, color, alpha=1.0):
        """Four-point star sparkle."""
        pts = []
        for i in range(8):
            ang = math.pi / 2 + i * math.pi / 4
            rad = s if i % 2 == 0 else s * 0.22
            pts.append((cx + rad * math.cos(ang), cy - rad * math.sin(ang)))
        self.polygon(pts, color, alpha)

    def pawprint(self, cx, cy, s, deg, color, alpha):
        th = math.radians(deg)
        ct, st = math.cos(th), math.sin(th)

        def place(dx, dy):
            return (cx + dx * ct - dy * st, cy + dx * st + dy * ct)

        x, y = place(0, 0.35 * s)
        self.rot_ellipse(x, y, 0.62 * s, 0.5 * s, deg, color, alpha)
        for dx, dy in ((-0.72, -0.28), (-0.26, -0.55), (0.26, -0.55),
                       (0.72, -0.28)):
            x, y = place(dx * s, dy * s)
            self.rot_ellipse(x, y, 0.24 * s, 0.32 * s, deg, color, alpha)


def vertical_gradient(cv, top, bottom):
    for y in range(cv.h):
        t = y / (cv.h - 1)
        # gentle ease so the top stays airy
        t = t * t * (3 - 2 * t)
        col = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
        cv.blend_span(y, 0, cv.w - 1, col, 1.0)


def draw():
    cv = Canvas(W, H)

    # ---- warm, soft background -------------------------------------------
    vertical_gradient(cv, C('#fff3df'), C('#ffd9c2'))
    # big soft halo behind the puppy
    for r, a in ((470, 0.10), (420, 0.12), (372, 0.14), (330, 0.16)):
        cv.ellipse(512, 500, r, r, C('#ffffff'), a)
    # faint paw prints + sparkles + hearts floating around
    paw = C('#f2a56b')
    cv.pawprint(128, 150, 46, -18, paw, 0.20)
    cv.pawprint(902, 196, 40, 22, paw, 0.18)
    cv.pawprint(856, 852, 52, 14, paw, 0.16)
    cv.pawprint(140, 880, 38, -24, paw, 0.15)
    cv.heart(150, 392, 26, C('#ff9db4'), 0.55)
    cv.heart(884, 430, 22, C('#ff9db4'), 0.5)
    cv.heart(820, 96, 17, C('#ffb3c6'), 0.6)
    cv.heart(214, 84, 15, C('#ffb3c6'), 0.55)
    for x, y, s in ((258, 210, 20), (776, 300, 16), (120, 620, 15),
                    (918, 660, 18), (700, 108, 13), (330, 96, 12)):
        cv.sparkle(x, y, s, C('#ffc95e'), 0.75)

    # ---- ground shadow ----------------------------------------------------
    for rx, ry, a in ((360, 62, 0.10), (320, 54, 0.12), (278, 46, 0.14)):
        cv.ellipse(512, 930, rx, ry, C('#c96f3f'), a)

    fur = C('#f7c873')        # warm golden fur
    fur_dark = C('#e09a4a')   # shading / ears
    fur_deep = C('#b96f30')
    cream = C('#fff6e8')
    pink = C('#ff8fab')
    ink = C('#3a2418')

    # ---- wagging tail (behind body, right side) ---------------------------
    cv.capsule(688, 866, 806, 786, 38, fur_dark)
    cv.capsule(786, 800, 844, 752, 33, fur_dark)
    cv.capsule(820, 772, 852, 744, 29, cream)

    # ---- body -------------------------------------------------------------
    cv.ellipse(512, 838, 238, 168, fur)                 # round tummy body
    cv.ellipse(512, 872, 150, 116, cream)               # cream belly
    # haunches
    cv.rot_ellipse(316, 880, 96, 66, -18, fur)
    cv.rot_ellipse(708, 880, 96, 66, 18, fur)

    # ---- collar (drawn before the head so the chin overlaps its top) -----
    cv.rot_ellipse(512, 748, 192, 54, 0, C('#ff6b9d'))
    cv.rot_ellipse(512, 738, 192, 48, 0, C('#ff87ab'))

    # ---- floppy ears (behind head) ---------------------------------------
    cv.rot_ellipse(238, 470, 108, 238, 16, fur_dark)
    cv.rot_ellipse(786, 470, 108, 238, -16, fur_dark)
    cv.rot_ellipse(252, 500, 66, 178, 16, C('#c97e3d'))
    cv.rot_ellipse(772, 500, 66, 178, -16, C('#c97e3d'))
    cv.rot_ellipse(262, 528, 38, 118, 16, C('#f4b8c1'), 0.85)   # inner ear
    cv.rot_ellipse(762, 528, 38, 118, -16, C('#f4b8c1'), 0.85)

    # ---- head -------------------------------------------------------------
    cv.ellipse(512, 452, 302, 282, fur)
    # soft top-light
    cv.ellipse(512, 340, 230, 160, C('#ffd98f'), 0.35)
    # cream blaze up the forehead (one soft layer)
    cv.rot_ellipse(512, 330, 52, 112, 0, cream, 0.65)
    # tan eye patch (viewer's right) for character, kept soft
    cv.ellipse(664, 446, 104, 114, fur_dark, 0.5)
    # cream muzzle / cheeks
    cv.ellipse(512, 596, 196, 142, cream)
    cv.ellipse(392, 566, 104, 92, cream, 0.95)
    cv.ellipse(632, 566, 104, 92, cream, 0.95)

    # little tuft of hair on top
    cv.rot_ellipse(478, 190, 20, 42, -22, fur)
    cv.rot_ellipse(520, 180, 20, 48, 4, fur)
    cv.rot_ellipse(560, 192, 18, 40, 26, fur)

    # ---- eyebrows (tiny soft arcs, raised in hopeful-cute) -----------------
    for sx, sgn in ((376, -1), (648, 1)):
        cv.capsule(sx - 30 * sgn, 358, sx, 350, 7, fur_deep, 0.45)
        cv.capsule(sx, 350, sx + 30 * sgn, 356, 7, fur_deep, 0.45)

    # ---- big glossy eyes ---------------------------------------------------
    for ex, sgn in ((376, -1), (648, 1)):
        cv.ellipse(ex, 464, 60, 72, ink)                       # eye
        cv.ellipse(ex, 500, 46, 34, C('#5a3620'), 0.8)         # warm lower iris
        cv.ellipse(ex - 18, 434, 17, 21, C('#ffffff'))         # main highlight
        cv.ellipse(ex + 20, 494, 9, 11, C('#ffffff'), 0.95)    # second sparkle
        # three tiny lashes at the outer top corner
        ox = ex + 52 * sgn
        cv.capsule(ox, 428, ox + 20 * sgn, 412, 6, ink)
        cv.capsule(ox - 8 * sgn, 412, ox + 12 * sgn, 392, 6, ink)

    # ---- blush (soft, layered) ---------------------------------------------
    for bx in (302, 722):
        cv.ellipse(bx, 582, 62, 36, pink, 0.22)
        cv.ellipse(bx, 582, 48, 28, pink, 0.28)
        cv.ellipse(bx, 582, 34, 20, pink, 0.30)

    # ---- nose + mouth + tongue --------------------------------------------
    cv.ellipse(512, 566, 54, 40, C('#4a2c1e'))                 # nose
    cv.ellipse(512, 552, 34, 20, C('#6b4230'))
    cv.ellipse(492, 550, 15, 9, C('#ffffff'), 0.85)            # nose shine
    # mouth: two soft smile arcs under the nose
    cv.capsule(512, 602, 512, 620, 6, ink)
    cv.capsule(512, 620, 478, 640, 6, ink)
    cv.capsule(478, 640, 452, 636, 6, ink)
    cv.capsule(512, 620, 546, 640, 6, ink)
    cv.capsule(546, 640, 572, 636, 6, ink)
    # tongue lolling out, centre
    cv.rot_ellipse(512, 678, 44, 58, 0, C('#ff8fab'))
    cv.rot_ellipse(512, 664, 34, 42, 0, C('#ffa4bc'))
    cv.capsule(512, 646, 512, 706, 5, C('#e56b8c'), 0.8)
    cv.ellipse(492, 656, 10, 16, C('#ffffff'), 0.55)

    # ---- freckle dots on the muzzle ---------------------------------------
    for fx, fy in ((428, 592), (452, 606), (596, 592), (572, 606)):
        cv.ellipse(fx, fy, 5, 5, C('#d9a05f'), 0.9)

    # ---- heart tag hanging on the collar -----------------------------------
    cv.ellipse(512, 756, 10, 10, C('#e56b8c'))
    cv.heart(512, 792, 30, C('#ffd166'))
    cv.heart(512, 788, 24, C('#ffe29a'))
    cv.ellipse(498, 772, 7, 9, C('#ffffff'), 0.8)

    # ---- front paws ---------------------------------------------------------
    for px_ in (408, 616):
        cv.rot_ellipse(px_, 934, 74, 48, 0, fur)
        cv.rot_ellipse(px_, 946, 66, 38, 0, cream)
        # short toe lines near the top edge of the paw
        cv.capsule(px_ - 26, 924, px_ - 26, 940, 4, C('#d9a05f'), 0.85)
        cv.capsule(px_, 920, px_, 938, 4, C('#d9a05f'), 0.85)
        cv.capsule(px_ + 26, 924, px_ + 26, 940, 4, C('#d9a05f'), 0.85)

    # ---- little pink bow on the left ear -----------------------------------
    cv.rot_ellipse(238, 318, 46, 30, -28, C('#ff6b9d'))
    cv.rot_ellipse(322, 318, 46, 30, 28, C('#ff6b9d'))
    cv.rot_ellipse(244, 314, 34, 20, -28, C('#ff87ab'))
    cv.rot_ellipse(316, 314, 34, 20, 28, C('#ff87ab'))
    cv.ellipse(280, 320, 19, 19, C('#e56b8c'))
    cv.ellipse(273, 313, 6, 6, C('#ffffff'), 0.75)

    return cv


def downscale(cv):
    """Box-downscale the supersampled canvas to SIZE x SIZE RGB rows."""
    rows = []
    px = cv.px
    w = cv.w
    for y in range(SIZE):
        row = bytearray(SIZE * 3)
        sy = y * SS
        for x in range(SIZE):
            sx = x * SS
            r = g = b = 0
            for dy in range(SS):
                base = ((sy + dy) * w + sx) * 3
                for dx in range(SS):
                    i = base + dx * 3
                    r += px[i]
                    g += px[i + 1]
                    b += px[i + 2]
            n = SS * SS
            o = x * 3
            row[o] = r // n
            row[o + 1] = g // n
            row[o + 2] = b // n
        rows.append(bytes(row))
    return rows


def write_png(path, rows):
    def chunk(tag, data):
        c = struct.pack('>I', len(data)) + tag + data
        return c + struct.pack('>I', zlib.crc32(tag + data) & 0xffffffff)

    raw = b''.join(b'\x00' + row for row in rows)
    png = (b'\x89PNG\r\n\x1a\n'
           + chunk(b'IHDR', struct.pack('>IIBBBBB', SIZE, SIZE, 8, 2, 0, 0, 0))
           + chunk(b'IDAT', zlib.compress(raw, 9))
           + chunk(b'IEND', b''))
    with open(path, 'wb') as f:
        f.write(png)


def main():
    out_dir = os.environ.get('OUTPUT_DIR') or '/output'
    os.makedirs(out_dir, exist_ok=True)
    rows = downscale(draw())
    write_png(os.path.join(out_dir, 'entry.png'), rows)


if __name__ == '__main__':
    main()
