"""Generate matwey-handball.svg: a framed handball-thrower badge with MATWEY lettering.

Requires fonttools and shapely; matplotlib is only needed for the optional PNG preview.
The lettering needs a bold TTF font (DejaVu Sans Bold recommended); see --font / LASERCUT_FONT.
All dimensions are millimetres; the SVG contains plain filled paths with evenodd holes.
"""

import argparse
import os

from fontTools.pens.basePen import BasePen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from shapely import affinity
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

MARGIN = 8.0
TEXT = "MATWEY"
TEXT_SIZE = 22.0
TEXT_TARGET_WIDTH = 80.0


class FlattenPen(BasePen):
    def __init__(self, glyphSet, steps=10):
        super().__init__(glyphSet)
        self.rings = []
        self.current = []
        self.steps = steps

    def _moveTo(self, p):
        if self.current:
            self.rings.append(self.current)
        self.current = [p]

    def _lineTo(self, p):
        self.current.append(p)

    def _curveToOne(self, p1, p2, p3):
        p0 = self.current[-1]
        for i in range(1, self.steps + 1):
            t = i / self.steps
            u = 1 - t
            self.current.append((
                u**3 * p0[0] + 3 * u**2 * t * p1[0] + 3 * u * t**2 * p2[0] + t**3 * p3[0],
                u**3 * p0[1] + 3 * u**2 * t * p1[1] + 3 * u * t**2 * p2[1] + t**3 * p3[1],
            ))

    def _qCurveToOne(self, p1, p2):
        p0 = self.current[-1]
        for i in range(1, self.steps + 1):
            t = i / self.steps
            u = 1 - t
            self.current.append((
                u**2 * p0[0] + 2 * u * t * p1[0] + t**2 * p2[0],
                u**2 * p0[1] + 2 * u * t * p1[1] + t**2 * p2[1],
            ))

    def _closePath(self):
        if self.current:
            self.rings.append(self.current)
            self.current = []

    def _endPath(self):
        self._closePath()


def as_poly(ring):
    p = Polygon(ring)
    return p if p.is_valid else p.buffer(0)


def find_font(explicit):
    candidates = [explicit, os.environ.get("LASERCUT_FONT")]
    try:
        import matplotlib
        candidates.append(os.path.join(
            os.path.dirname(matplotlib.__file__), "mpl-data", "fonts", "ttf", "DejaVuSans-Bold.ttf"))
    except ImportError:
        pass
    candidates.append("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")
    for candidate in candidates:
        if candidate and os.path.isfile(candidate):
            return candidate
    raise SystemExit("No bold TTF font found. Pass --font /path/to/font.ttf or set LASERCUT_FONT.")


def text_polygons(font_path):
    font = TTFont(font_path)
    glyphset = font.getGlyphSet()
    cmap = font.getBestCmap()
    upem = font["head"].unitsPerEm
    cap_h = getattr(font["OS/2"], "sCapHeight", int(0.729 * upem)) / upem
    scale = TEXT_SIZE / upem
    normal_w = sum(scale * glyphset[cmap[ord(c)]].width for c in TEXT)
    xs = TEXT_TARGET_WIDTH / normal_w
    baseline = 10 + (20 - cap_h * TEXT_SIZE) / 2
    cursor = -TEXT_TARGET_WIDTH / 2
    polys = []
    for ch in TEXT:
        glyph = glyphset[cmap[ord(ch)]]
        pen = FlattenPen(glyphset)
        glyph.draw(TransformPen(pen, (scale * xs, 0, 0, scale, cursor, baseline)))
        if pen.rings:
            rings = [as_poly(r) for r in pen.rings]
            rings.sort(key=lambda p: p.area, reverse=True)
            polys.append(rings[0])
        cursor += scale * xs * glyph.width
    return unary_union(polys)


def build_design(font_path):
    frame = Polygon([(-45, 0), (45, 0), (55, 10), (55, 110), (45, 120), (-45, 120), (-55, 110), (-55, 10)])
    frame_wood = frame.difference(frame.buffer(-4))
    divider = box(-54, 34, 54, 38)
    band = box(-54, 10, 54, 30)
    band_wood = band.difference(text_polygons(font_path))
    figure = unary_union([
        LineString([(0, 64), (10, 86)]).buffer(6.5, cap_style="round"),
        Point(16, 96).buffer(8),
        LineString([(10, 86), (-6, 98), (-14, 106)]).buffer(3, cap_style="round"),
        Point(-16, 112.5).buffer(5.5),
        LineString([(10, 86), (26, 78), (37, 70)]).buffer(3, cap_style="round"),
        LineString([(0, 64), (22, 66), (17, 51)]).buffer(4.5, cap_style="round"),
        LineString([(0, 64), (-13, 52), (-21, 40)]).buffer(4.5, cap_style="round"),
    ])
    figure = affinity.translate(figure, -7, 0)
    return unary_union([frame_wood, divider, band_wood, figure])


def iter_polygons(geom):
    if geom.geom_type == "Polygon":
        yield geom
    elif geom.geom_type in ("MultiPolygon", "GeometryCollection"):
        for g in geom.geoms:
            yield from iter_polygons(g)


def fmt(v):
    return f"{v:.2f}".rstrip("0").rstrip(".")


def layout(geom):
    minx, miny, maxx, maxy = geom.bounds
    return {
        "fx": lambda x: x - minx + MARGIN,
        "fy": lambda y: maxy - y + MARGIN,
        "W": maxx - minx + 2 * MARGIN,
        "H": maxy - miny + 2 * MARGIN,
    }


def geom_to_path(geom, lay):
    parts = []
    for poly in iter_polygons(geom):
        for ring in [poly.exterior] + list(poly.interiors):
            coords = [(lay["fx"](x), lay["fy"](y)) for x, y in ring.coords]
            parts.append("M" + " L".join(f"{fmt(x)},{fmt(y)}" for x, y in coords) + " Z")
    return " ".join(parts)


def render_svg(geom, out_path, lay):
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{fmt(lay["W"])}mm" height="{fmt(lay["H"])}mm" viewBox="0 0 {fmt(lay["W"])} {fmt(lay["H"])}">
  <path fill="#000000" fill-rule="evenodd" d="{geom_to_path(geom, lay)}"/>
</svg>
'''
    with open(out_path, "w") as f:
        f.write(svg)


def render_preview(geom, png_path, lay):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Polygon as MplPolygon

    fig, ax = plt.subplots(figsize=(lay["W"] / 25.4, lay["H"] / 25.4), dpi=150)
    ax.set_xlim(0, lay["W"])
    ax.set_ylim(lay["H"], 0)
    ax.axis("off")
    fig.subplots_adjust(0, 0, 1, 1)
    for poly in iter_polygons(geom):
        ext = [(lay["fx"](x), lay["fy"](y)) for x, y in poly.exterior.coords]
        ax.add_patch(MplPolygon(ext, closed=True, facecolor="black", edgecolor="none"))
        for hole_ring in poly.interiors:
            hole = [(lay["fx"](x), lay["fy"](y)) for x, y in hole_ring.coords]
            ax.add_patch(MplPolygon(hole, closed=True, facecolor="white", edgecolor="none"))
    fig.savefig(png_path, facecolor="white")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--font", help="Path to a bold TTF font for the lettering")
    parser.add_argument("--out", default="matwey-handball.svg", help="Output SVG path")
    parser.add_argument("--preview", help="Optional PNG preview path (requires matplotlib)")
    args = parser.parse_args()

    geom = build_design(find_font(args.font))
    lay = layout(geom)
    render_svg(geom, args.out, lay)
    if args.preview:
        render_preview(geom, args.preview, lay)

    parts = list(geom.geoms) if geom.geom_type == "MultiPolygon" else [geom]
    print(f"Wrote {args.out} ({lay['W']:.1f} x {lay['H']:.1f} mm, {len(parts)} connected part(s))")


if __name__ == "__main__":
    main()
