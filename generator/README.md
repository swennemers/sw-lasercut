# SVG generator

`generate_svg.py` creates `matwey-handball.svg` (in the repo root): a framed badge with a
handball thrower at the top and "MATWEY" on a band at the bottom. Everything is one connected
piece; the SVG uses plain filled paths with evenodd holes, sized in millimetres.

## Dependencies

- Python 3
- `fonttools` and `shapely` (generation)
- `matplotlib` (only for the optional PNG preview)

## Usage

```sh
pip install fonttools shapely matplotlib
python3 generate_svg.py --out ../matwey-handball.svg --preview preview.png
```

The lettering needs a bold TTF font. The script looks for DejaVu Sans Bold via matplotlib's
bundled fonts and then `/usr/share/fonts/truetype/dejavu/`; override with `--font` or the
`LASERCUT_FONT` environment variable.

Edit the geometry in `build_design()` and the text constants at the top of the script to
change the design. Regenerating with unchanged inputs reproduces the committed SVG exactly.
