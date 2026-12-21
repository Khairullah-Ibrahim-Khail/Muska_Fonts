"""The six families: one skeleton, six ways of drawing it.

A style turns a glyph's primitives (strokes, loops, dots, boxes) into
outlines. Every style emits the same points in the same order for every
weight, so each family builds into a variable font.
"""
import math

from . import geometry as geo


def _edge_caps(g, pts, caps):
    """Mark butt ends that sit on a joining edge: they must stay square."""
    out = list(caps)
    for i, end in ((0, pts[0]), (1, pts[-1])):
        if caps[i] == "bt":
            for edge in (g.edge_l, g.edge_r):
                if edge is not None and abs(end[0] - edge) < 0.01:
                    out[i] = "edge"
    return tuple(out)


class Style:
    """Muska: square corners, square dots, one stroke width."""

    family = "Muska"
    pashto = "موسکا"
    meaning = "smile — the main square family"
    description = "Square corners, monoline, square dots"
    # (weight class, style name, master value = stroke width)
    masters = [(300, "Light", 48), (400, "Regular", 80), (700, "Bold", 118)]
    corner = "square"

    def geometry_S(self, value):
        return value

    def corner_size(self, w):
        return 0.0

    # --- primitive renderers, returning tagged contours -------------------
    def line(self, g, pts, caps, w):
        return [geo.stroke(pts, w, caps)]

    def loop(self, g, pts, w):
        return geo.closed_stroke(pts, w)

    def dot(self, g, c, size):
        x, y = c
        return [geo.rect(x - size / 2, y - size / 2, x + size / 2, y + size / 2)]

    def box(self, g, r):
        return [geo.rect(*r)]

    def poly(self, g, pts):
        return [geo.polygon(pts)]

    # --- whole glyph -------------------------------------------------------
    def render(self, g):
        out = []
        for prim in g.prims:
            kind = prim[0]
            if kind == "line":
                _, pts, caps, w = prim
                contours = self.line(g, pts, _edge_caps(g, pts, caps), w)
                size = self.corner_size(w)
            elif kind == "loop":
                _, pts, w = prim
                contours = self.loop(g, pts, w)
                size = self.corner_size(w)
            elif kind == "dot":
                _, c, sz = prim
                contours = self.dot(g, c, sz)
                size = self.corner_size(sz)
            elif kind == "box":
                r = prim[1]
                contours = self.box(g, r)
                size = self.corner_size(min(abs(r[2] - r[0]), abs(r[3] - r[1])))
            else:
                contours = self.poly(g, prim[1])
                size = self.corner_size(g.p.S) * 0.5
            out.extend(geo.treat_corners(c, size, self.corner) for c in contours)
        return out

    def post(self, contours, advance, anchors, join_l, join_r, p):
        """Last step for a placed glyph; the pixel family snaps to its grid here."""
        return contours, advance, anchors


class Round(Style):
    family = "Spogmai"
    pashto = "سپوږمۍ"
    meaning = "moon — soft and round"
    description = "Rounded corners and round dots"
    corner = "round"

    def corner_size(self, w):
        return 0.46 * w


class Chamfer(Style):
    family = "Almas"
    pashto = "الماس"
    meaning = "diamond — cut like a gem"
    description = "45° cut corners, faceted dots"
    corner = "chamfer"

    def corner_size(self, w):
        return 0.3 * w + 6


class Contrast(Style):
    """Thick horizontals, thin verticals: the rhythm of a reed pen."""

    family = "Rana"
    pashto = "رڼا"
    meaning = "light — elegant contrast"
    description = "Thick horizontals, thin verticals, lozenge dots"
    masters = [(300, "Light", 54), (400, "Regular", 88), (700, "Bold", 128)]

    def thin(self, w):
        return 0.34 * w + 14

    def _w(self, w, a, b):
        dx, dy = b[0] - a[0], b[1] - a[1]
        c = abs(dx) / math.hypot(dx, dy)
        return self.thin(w) + (w - self.thin(w)) * c ** 1.5

    def line(self, g, pts, caps, w):
        widths = [self._w(w, a, b) for a, b in zip(pts, pts[1:])]
        return [geo.stroke(pts, w, caps, widths)]

    def loop(self, g, pts, w):
        n = len(pts)
        widths = [self._w(w, pts[i], pts[(i + 1) % n]) for i in range(n)]
        return geo.closed_stroke(pts, w, widths)

    def dot(self, g, c, size):
        x, y = c
        a, b = 0.68 * size, 0.5 * size
        return [geo.polygon([(x - a, y), (x, y + b), (x + a, y), (x, y - b)])]


class Stencil(Style):
    """Strokes are cut where they meet, like letters sprayed through a stencil."""

    family = "Ghar"
    pashto = "غر"
    meaning = "mountain — strong and cut"
    description = "Stencil cuts at every corner and junction"
    masters = [(300, "Light", 56), (400, "Regular", 88), (700, "Bold", 124)]

    def gap(self, w):
        return 0.16 * w + 12

    def _owner(self, a, b, c):
        """At vertex b, the more horizontal segment keeps the corner.
        Returns None where the line runs straight on (no cut there)."""
        cross = (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])
        if abs(cross) < 1e-6:
            return None
        h1 = abs(b[0] - a[0]) / math.hypot(b[0] - a[0], b[1] - a[1])
        h2 = abs(c[0] - b[0]) / math.hypot(c[0] - b[0], c[1] - b[1])
        return 0 if h1 >= h2 else 1

    def _segments(self, pts, ends, w, closed):
        h, gap = w / 2, self.gap(w)
        n = len(pts)
        segs = range(n) if closed else range(n - 1)
        out = []
        for i in segs:
            a, b = pts[i], pts[(i + 1) % n]
            length = math.hypot(b[0] - a[0], b[1] - a[1])
            ext = []
            for k, v in ((0, i), (1, (i + 1) % n)):
                at_start_of_line = (not closed) and v == 0 and k == 0
                at_end_of_line = (not closed) and v == n - 1 and k == 1
                if at_start_of_line or at_end_of_line:
                    cap = ends[0] if at_start_of_line else ends[1]
                    if cap == "bt":  # meets another stroke: leave a gap
                        ext.append(-(h + gap))
                    else:
                        ext.append(cap)
                    continue
                prev, nxt = pts[v - 1], pts[(v + 1) % n]
                mine = 1 if k == 0 else 0  # this segment leaves (1) or enters (0) v
                owner = self._owner(prev, pts[v], nxt)
                if owner is None:
                    ext.append(0.0)
                else:
                    ext.append(h if owner == mine else -(h + gap))
            # never let a short piece vanish or turn inside out
            num = [e if isinstance(e, (int, float)) else (h if e == "sq" else 0) for e in ext]
            if length + num[0] + num[1] < 0.35 * length:
                scale = (0.65 * length) / max(1e-6, -(min(num[0], 0) + min(num[1], 0)))
                num = [v * scale if v < 0 else v for v in num]
                ext = [num[j] if isinstance(ext[j], (int, float)) else ext[j] for j in range(2)]
            caps = tuple(e if e in ("edge", "sq") else float(e) for e in ext)
            out.append(geo.stroke([a, b], w, caps))
        return out

    def line(self, g, pts, caps, w):
        return self._segments(pts, caps, w, closed=False)

    def loop(self, g, pts, w):
        return self._segments(pts, None, w, closed=True)


class Pixel(Style):
    """Square pixels on a 50-unit grid; the weight sets the pixel size."""

    family = "Storay"
    pashto = "ستوری"
    meaning = "star — points of light"
    description = "LED pixel grid, square pixels"
    CELL = 50
    REF_S = 100  # skeleton drawn two pixels thick, then sampled
    # master value = pixel size as a share of the cell
    masters = [(300, "Light", 0.52), (400, "Regular", 0.74), (700, "Bold", 1.0)]

    def geometry_S(self, value):
        return self.REF_S

    def post(self, contours, advance, anchors, join_l, join_r, p):
        cell = self.CELL
        adv = 0 if advance <= 0 else max(cell, math.ceil(advance / cell - 1e-6) * cell)
        if not contours:
            return [], adv, anchors
        ys = [q[1] for c in contours for q in c]
        xs = [q[0] for c in contours for q in c]
        c0, c1 = math.floor(min(xs) / cell), math.ceil(max(xs) / cell)
        r0, r1 = math.floor(min(ys) / cell), math.ceil(max(ys) / cell)
        on = set()
        for col in range(c0, c1):
            for row in range(r0, r1):
                if geo.winding(contours, (col + 0.5) * cell, (row + 0.5) * cell):
                    on.add((col, row))
        bar_rows = [r for r in range(r0, r1) if 0 < (r + 0.5) * cell < self.REF_S]
        for row in bar_rows:  # joins must run unbroken to the glyph edges
            cols = sorted(c for c, r in on if r == row)
            if join_r and cols:
                on.update((c, row) for c in range(cols[-1], adv // cell))
            if join_l and cols:
                on.update((c, row) for c in range(0, cols[0] + 1))
        size = cell * self.k
        pad = (cell - size) / 2
        out = []
        for col, row in sorted(on):
            x0, y0 = col * cell + pad, row * cell + pad
            out.append([(x0, y0, True), (x0, y0 + size, True),
                        (x0 + size, y0 + size, True), (x0 + size, y0, True)])
        snapped = {k2: (round(x / cell) * cell, round(y / cell) * cell)
                   for k2, (x, y) in anchors.items()}
        return out, adv, snapped


FAMILIES = [Style, Round, Chamfer, Contrast, Stencil, Pixel]
